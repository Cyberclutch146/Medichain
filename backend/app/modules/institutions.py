"""Institutions (labs, clinics, hospitals) discovery and registration routes (B1)."""

import uuid
from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import policy
from app.core.security import current_user, require_role
from app.db.models import Institution, User
from app.db.session import get_session

router = APIRouter(prefix="/institutions", tags=["institutions"])


class InstitutionIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    kind: Literal["lab", "clinic", "hospital"] = "lab"
    name: str = Field(min_length=2, max_length=200)
    accreditation: str | None = Field(None, max_length=120)
    signing_address: str | None = Field(None, max_length=42)


class InstitutionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    kind: str
    name: str
    accreditation: str | None
    signing_address: str | None
    verified_at: datetime | None


async def resolve_institution(
    db: AsyncSession,
    issuer_inst_id: uuid.UUID | None,
    issuer_name: str | None,
) -> uuid.UUID | None:
    if issuer_inst_id is not None:
        inst = await db.get(Institution, issuer_inst_id)
        if inst is None:
            raise HTTPException(404, "Institution not found")
        return inst.id
    if issuer_name and issuer_name.strip():
        clean = issuer_name.strip()
        existing = await db.scalar(select(Institution).where(func.lower(Institution.name) == clean.lower()))
        if existing is not None:
            return existing.id
        inst = Institution(kind="lab", name=clean)
        db.add(inst)
        await db.flush()
        return inst.id
    return None


@router.get("", response_model=list[InstitutionOut])
async def list_institutions(
    kind: Literal["lab", "clinic", "hospital"] | None = Query(None),
    q: str | None = Query(None, max_length=100),
    _: User = Depends(current_user),
    db: AsyncSession = Depends(get_session),
) -> list[Institution]:
    # Verified only: an unverified row holds whatever one patient typed as their lab's name.
    stmt = select(Institution).where(Institution.verified_at.is_not(None)).order_by(Institution.name)
    if kind is not None:
        stmt = stmt.where(Institution.kind == kind)
    if q and q.strip():
        stmt = stmt.where(func.lower(Institution.name).contains(q.strip().lower()))
    return list((await db.scalars(stmt)).all())


@router.post("", status_code=201, response_model=InstitutionOut)
async def create_institution(
    body: InstitutionIn,
    _: User = Depends(require_role("admin")),
    db: AsyncSession = Depends(get_session),
) -> Institution:
    inst = Institution(
        kind=body.kind,
        name=body.name.strip(),
        accreditation=body.accreditation.strip() if body.accreditation else None,
        signing_address=body.signing_address.strip() if body.signing_address else None,
        verified_at=policy.now(),
    )
    db.add(inst)
    await db.commit()
    await db.refresh(inst)
    return inst
