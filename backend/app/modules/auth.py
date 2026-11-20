"""Auth and profile routes (Tech Spec §7): session exchange and /me."""

import uuid

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import current_user
from app.db.models import User
from app.db.session import get_session

router = APIRouter(tags=["auth"])


class Profile(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    role: str
    email: str | None
    full_name: str | None
    phone: str | None


class ProfileUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")  # role and id can never be set through this route
    full_name: str | None = Field(None, max_length=120)
    phone: str | None = Field(None, max_length=20)


@router.post("/auth/session/exchange", response_model=Profile)
async def exchange_session(user: User = Depends(current_user)) -> User:
    """Validate the Supabase token, create or update the user, return profile and role."""
    return user


@router.get("/me", response_model=Profile)
async def read_me(user: User = Depends(current_user)) -> User:
    return user


@router.patch("/me", response_model=Profile)
async def update_me(body: ProfileUpdate, user: User = Depends(current_user), db: AsyncSession = Depends(get_session)) -> User:
    # `user` belongs to this request's session (FastAPI shares the dependency), so a commit saves it.
    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(user, field, value)
    await db.commit()
    return user
