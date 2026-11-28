"""Bearer-token verification and the current-user dependency. Roles come only from the
token's `app_metadata`, which Supabase lets the server set and the user cannot edit."""

import uuid
from functools import lru_cache

import httpx
import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.db.models import ROLES, User
from app.db.session import get_session

_bearer = HTTPBearer(auto_error=False)
_FIREBASE_NS = uuid.UUID("7f3b5c42-9c88-4c11-9c2d-4c8d1f0a5e91")
_FIREBASE_JWKS_URL = "https://www.googleapis.com/service_accounts/v1/jwk/securetoken@system.gserviceaccount.com"
PHONE_OTP_ISSUER = "medichain-phone-otp"


def normalize_phone(phone: str) -> str:
    return "".join(ch for ch in phone.strip() if ch.isdigit() or ch == "+")


def phone_otp_signing_secret(settings) -> str | None:
    return settings.phone_otp_secret or settings.master_kek


@lru_cache
def _jwks() -> jwt.PyJWKClient:
    return jwt.PyJWKClient(f"{get_settings().supabase_url}/auth/v1/.well-known/jwks.json", cache_keys=True)


@lru_cache
def _firebase_jwks() -> jwt.PyJWKClient:
    return jwt.PyJWKClient(_FIREBASE_JWKS_URL, cache_keys=True)


def verify_firebase_token(token: str, project_id: str) -> dict:
    key = _firebase_jwks().get_signing_key_from_jwt(token).key
    claims = jwt.decode(
        token,
        key,
        algorithms=["RS256"],
        audience=project_id,
        issuer=f"https://securetoken.google.com/{project_id}",
    )
    if not str(claims.get("sub") or "").strip():
        raise jwt.InvalidTokenError("Missing Firebase user id")
    claims["_auth_provider"] = "firebase"
    return claims


def verify_token(token: str) -> dict:
    s = get_settings()
    try:
        otp_secret = phone_otp_signing_secret(s)
        if otp_secret:
            unverified = jwt.decode(token, options={"verify_signature": False})
            if unverified.get("iss") == PHONE_OTP_ISSUER:
                claims = jwt.decode(token, otp_secret, algorithms=["HS256"], audience=s.jwt_audience, issuer=PHONE_OTP_ISSUER)
                claims["_auth_provider"] = "twilio_phone"
                return claims
        if s.firebase_project_id:
            unverified = jwt.decode(token, options={"verify_signature": False})
            expected_iss = f"https://securetoken.google.com/{s.firebase_project_id}"
            if unverified.get("iss") == expected_iss or not (s.supabase_url or s.supabase_jwt_secret):
                return verify_firebase_token(token, s.firebase_project_id)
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
    if claims.get("_auth_provider") == "firebase":
        role = (claims.get("app_metadata") or {}).get("role") or claims.get("role")
    else:
        role = (claims.get("app_metadata") or {}).get("role")
    return role if role in ROLES else "patient"


def _user_id_from_claims(claims: dict) -> uuid.UUID:
    raw_sub = str(claims.get("sub") or "")
    try:
        return uuid.UUID(raw_sub)
    except ValueError:
        if claims.get("_auth_provider") == "firebase" and raw_sub.strip():
            project_id = get_settings().firebase_project_id or "firebase"
            return uuid.uuid5(_FIREBASE_NS, f"{project_id}:{raw_sub}")
        raise


async def sync_user(db: AsyncSession, claims: dict) -> User:
    """Create the user on first sight; keep role, email, and phone in step with the IdP."""
    try:
        user_id = _user_id_from_claims(claims)
    except ValueError:
        raise HTTPException(401, "Invalid token subject") from None
    is_firebase = claims.get("_auth_provider") == "firebase"
    is_phone_otp = claims.get("_auth_provider") == "twilio_phone"
    explicit_claim_role = (claims.get("app_metadata") or {}).get("role") or (claims.get("role") if is_firebase else None)
    role = role_from_claims(claims)
    email = claims.get("email")
    # The only way a phone reaches the database: verified by the IdP or our own SMS code.
    raw_phone = claims.get("phone") or claims.get("phone_number")
    phone = normalize_phone(raw_phone) if raw_phone else None
    if phone:
        holder = await db.scalar(select(User.id).where(User.phone == phone, User.deleted_at.is_(None)))
        if holder is not None and holder != user_id:
            phone = None  # another live account already holds it (one phone, one account)
    name = claims.get("name")
    user = await db.get(User, user_id)
    if user is None:
        user = User(id=user_id, role=role, email=email, phone=phone, full_name=name)
        db.add(user)
    elif user.deleted_at is not None:
        raise HTTPException(401, "Account has been deleted")
    else:
        # A token without an explicit role (or a stale one minted before an admin verified a
        # doctor) must not overwrite the role the database already holds.
        preserve_db_role = explicit_claim_role not in ROLES or is_phone_otp
        target_role = user.role if preserve_db_role else role
        next_name = user.full_name or name
        next_email = email if email is not None else user.email
        if (user.role, user.email, phone and user.phone, user.full_name) != (target_role, next_email, phone and phone, next_name):
            user.role, user.email = target_role, next_email
            if phone:
                user.phone = phone
            if next_name and not user.full_name:
                user.full_name = next_name
        else:
            return user
    await db.commit()
    await db.refresh(user)
    return user


async def current_user(claims: dict = Depends(current_claims), db: AsyncSession = Depends(get_session)) -> User:
    return await sync_user(db, claims)


async def optional_user(
    cred: HTTPAuthorizationCredentials | None = Depends(_bearer),
    db: AsyncSession = Depends(get_session),
) -> User | None:
    """Resolve the signed-in user when a valid bearer token is present, else None."""
    if cred is None:
        return None
    try:
        claims = verify_token(cred.credentials)
        return await sync_user(db, claims)
    except HTTPException:
        return None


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
