"""Bearer-token verification and the current-user dependency. Roles come only from the
token's `app_metadata`, which Supabase lets the server set and the user cannot edit."""

import uuid
from functools import lru_cache

import httpx
import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.db.models import ROLES, User
from app.db.session import get_session

_bearer = HTTPBearer(auto_error=False)


@lru_cache
def _jwks() -> jwt.PyJWKClient:
    return jwt.PyJWKClient(f"{get_settings().supabase_url}/auth/v1/.well-known/jwks.json", cache_keys=True)


def verify_token(token: str) -> dict:
    s = get_settings()
    try:
        if s.supabase_jwt_secret:
            return jwt.decode(token, s.supabase_jwt_secret, algorithms=["HS256"], audience=s.jwt_audience)
        if s.supabase_url:
            key = _jwks().get_signing_key_from_jwt(token).key
            return jwt.decode(token, key, algorithms=["ES256", "RS256"], audience=s.jwt_audience)
    except jwt.PyJWTError:
        raise HTTPException(401, "Invalid or expired token") from None
    raise HTTPException(401, "Token verification is not configured")


async def current_claims(cred: HTTPAuthorizationCredentials | None = Depends(_bearer)) -> dict:
    if cred is None:
        raise HTTPException(401, "Missing bearer token")
    return verify_token(cred.credentials)


def role_from_claims(claims: dict) -> str:
    role = (claims.get("app_metadata") or {}).get("role")
    return role if role in ROLES else "patient"


async def sync_user(db: AsyncSession, claims: dict) -> User:
    """Create the user on first sight; keep role and email in step with Supabase after that."""
    try:
        user_id = uuid.UUID(str(claims.get("sub")))
    except ValueError:
        raise HTTPException(401, "Invalid token subject") from None
    role, email, phone = role_from_claims(claims), claims.get("email"), claims.get("phone")
    user = await db.get(User, user_id)
    if user is None:
        user = User(id=user_id, role=role, email=email, phone=phone)
        db.add(user)
    elif user.deleted_at is not None:
        raise HTTPException(401, "Account has been deleted")
    elif (user.role, user.email, phone and user.phone) != (role, email, phone and phone):
        user.role, user.email = role, email
        if phone:
            user.phone = phone
    else:
        return user
    await db.commit()
    await db.refresh(user)
    return user


async def current_user(claims: dict = Depends(current_claims), db: AsyncSession = Depends(get_session)) -> User:
    return await sync_user(db, claims)


def require_role(*roles: str):
    """Dependency factory: 403 unless the current user has one of `roles`."""

    async def check(user: User = Depends(current_user)) -> User:
        if user.role not in roles:
            raise HTTPException(403, "Not allowed for this role")
        return user

    return check


async def set_supabase_role(user_id: uuid.UUID, role: str) -> None:
    """Update app_metadata.role in Supabase Auth when admin credentials are configured."""
    s = get_settings()
    if not (s.supabase_url and s.supabase_service_key):
        return
    async with httpx.AsyncClient(timeout=15) as c:
        r = await c.put(
            f"{s.supabase_url}/auth/v1/admin/users/{user_id}",
            headers={
                "Authorization": f"Bearer {s.supabase_service_key}",
                "apikey": s.supabase_service_key,
            },
            json={"app_metadata": {"role": role}},
        )
        r.raise_for_status()
