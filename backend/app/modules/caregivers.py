"""Family caregiver invites, guardian-managed dependant profiles, and care relationships (A5)."""

import uuid
from datetime import date, datetime
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import policy, storage
from app.core.security import current_user, require_role
from app.db.models import CareRelationship, PatientProfile, User
from app.db.session import get_session
from app.modules import audit
from app.core.security import normalize_phone
from app.modules.auth import shred_account, sole_managed_dependants
from app.modules.doctors import phone_variants

router = APIRouter(prefix="/care", tags=["caregivers"])


class CareInviteIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    caregiver_phone: str = Field(min_length=6, max_length=24)
    scope: Literal["view", "manage"] = "view"


class DependantIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    full_name: str = Field(min_length=1, max_length=120)
    date_of_birth: date | None = None
    sex_at_birth: Literal["female", "male", "other", "prefer_not_to_say"] | None = None
    preferred_language: Literal["en", "hi"] = "en"


class CareRelationshipOut(BaseModel):
    id: uuid.UUID
    patient_id: uuid.UUID
    patient_name: str | None
    caregiver_id: uuid.UUID | None
    caregiver_name: str | None
    caregiver_phone: str | None
    scope: str
    status: str
    has_login: bool
    accepted_at: datetime | None
    revoked_at: datetime | None


class CareSummaryOut(BaseModel):
    as_patient: list[CareRelationshipOut]
    as_caregiver: list[CareRelationshipOut]
    incoming_invites: list[CareRelationshipOut]


def _status(rel: CareRelationship) -> str:
    if rel.revoked_at is not None:
        return "revoked"
    if rel.accepted_at is None:
        return "pending"
    return "active"


async def _out(db: AsyncSession, rel: CareRelationship) -> CareRelationshipOut:
    pat = await db.get(User, rel.patient_id)
    cg = await db.get(User, rel.caregiver_id) if rel.caregiver_id else None
    return CareRelationshipOut(
        id=rel.id,
        patient_id=rel.patient_id,
        patient_name=pat.full_name if pat else None,
        caregiver_id=rel.caregiver_id,
        caregiver_name=cg.full_name if cg else None,
        caregiver_phone=rel.caregiver_phone,
        scope=rel.scope,
        status=_status(rel),
        has_login=pat.has_login if pat else True,
        accepted_at=policy.aware(rel.accepted_at) if rel.accepted_at else None,
        revoked_at=policy.aware(rel.revoked_at) if rel.revoked_at else None,
    )


@router.post("/invites", status_code=201, response_model=CareRelationshipOut)
async def invite_caregiver(
    body: CareInviteIn,
    user: User = Depends(require_role("patient")),
    db: AsyncSession = Depends(get_session),
) -> CareRelationshipOut:
    phone = normalize_phone(body.caregiver_phone)
    if len(phone) < 7:
        raise HTTPException(422, "Enter a valid phone number")
    existing_cg = await db.scalar(select(User).where(User.phone.in_(phone_variants(phone)), User.deleted_at.is_(None)))
    if existing_cg and existing_cg.id == user.id:
        raise HTTPException(400, "Cannot invite yourself as a caregiver")
    rel = CareRelationship(
        patient_id=user.id,
        caregiver_id=existing_cg.id if existing_cg else None,
        caregiver_phone=phone,
        scope=body.scope,
        created_by=user.id,
        starts_at=policy.now(),
    )
    db.add(rel)
    await db.flush()
    await audit.record(db, actor_id=user.id, patient_id=user.id, action="care_invite")
    await db.commit()
    await db.refresh(rel)
    return await _out(db, rel)


@router.post("/invites/{relationship_id}/accept", response_model=CareRelationshipOut)
async def accept_invite(
    relationship_id: uuid.UUID,
    user: User = Depends(current_user),
    db: AsyncSession = Depends(get_session),
) -> CareRelationshipOut:
    rel = await db.get(CareRelationship, relationship_id)
    if rel is None or rel.revoked_at is not None:
        raise HTTPException(404, "Care invite not found")
    matches_id = rel.caregiver_id == user.id
    matches_phone = rel.caregiver_id is None and bool(user.phone) and rel.caregiver_phone in phone_variants(user.phone)
    if not (matches_id or matches_phone):
        raise HTTPException(403, "This invite is not addressed to you")
    rel.caregiver_id = user.id
    if rel.accepted_at is None:
        rel.accepted_at = policy.now()
    await audit.record(
        db,
        actor_id=user.id,
        patient_id=rel.patient_id,
        action="care_accept",
        on_behalf_of=rel.patient_id,
    )
    await db.commit()
    await db.refresh(rel)
    return await _out(db, rel)


@router.post("/dependants", status_code=201, response_model=CareRelationshipOut)
async def create_dependant(
    body: DependantIn,
    user: User = Depends(require_role("patient")),
    db: AsyncSession = Depends(get_session),
) -> CareRelationshipOut:
    dep_id = uuid.uuid4()
    dep = User(id=dep_id, role="patient", full_name=body.full_name.strip(), has_login=False)
    db.add(dep)
    await db.flush()
    db.add(
        PatientProfile(
            user_id=dep_id,
            date_of_birth=body.date_of_birth,
            sex_at_birth=body.sex_at_birth,
            preferred_language=body.preferred_language,
        )
    )
    rel = CareRelationship(
        patient_id=dep_id,
        caregiver_id=user.id,
        scope="manage",
        created_by=user.id,
        starts_at=policy.now(),
        accepted_at=policy.now(),
    )
    db.add(rel)
    await db.flush()
    await audit.record(
        db,
        actor_id=user.id,
        patient_id=dep_id,
        action="create_dependant",
        on_behalf_of=dep_id,
    )
    await db.commit()
    await db.refresh(rel)
    return await _out(db, rel)


@router.delete("/dependants/{patient_id}", status_code=204)
async def delete_dependant(
    patient_id: uuid.UUID,
    user: User = Depends(current_user),
    db: AsyncSession = Depends(get_session),
) -> Response:
    """A managing caregiver erases a profile that has no login of its own, with all its records."""
    dep = await db.get(User, patient_id)
    if dep is None or dep.has_login or dep.deleted_at is not None or (
        await policy.active_care_relationship(db, patient_id, user.id, scopes=("manage",)) is None
    ):
        raise HTTPException(404, "Dependant not found")
    storage_keys = await shred_account(db, dep)
    await audit.record(db, actor_id=user.id, patient_id=patient_id, action="delete_dependant", on_behalf_of=patient_id)
    await db.commit()
    for key in storage_keys:
        await storage.delete(key)
    return Response(status_code=204)


@router.get("/relationships", response_model=CareSummaryOut)
async def list_relationships(
    user: User = Depends(current_user),
    db: AsyncSession = Depends(get_session),
) -> CareSummaryOut:
    as_pat_rows = (
        await db.scalars(
            select(CareRelationship)
            .where(CareRelationship.patient_id == user.id, CareRelationship.revoked_at.is_(None))
            .order_by(CareRelationship.created_at.desc())
        )
    ).all()
    cg_cond = [CareRelationship.caregiver_id == user.id]
    if user.phone:
        cg_cond.append(CareRelationship.caregiver_phone.in_(phone_variants(user.phone)))
    cg_rows = (
        await db.scalars(
            select(CareRelationship)
            .where(or_(*cg_cond), CareRelationship.revoked_at.is_(None))
            .order_by(CareRelationship.created_at.desc())
        )
    ).all()
    active_cg = [r for r in cg_rows if r.accepted_at is not None]
    incoming = [r for r in cg_rows if r.accepted_at is None]
    return CareSummaryOut(
        as_patient=[await _out(db, r) for r in as_pat_rows],
        as_caregiver=[await _out(db, r) for r in active_cg],
        incoming_invites=[await _out(db, r) for r in incoming],
    )


@router.delete("/relationships/{relationship_id}", status_code=204)
async def revoke_relationship(
    relationship_id: uuid.UUID,
    user: User = Depends(current_user),
    db: AsyncSession = Depends(get_session),
) -> Response:
    rel = await db.get(CareRelationship, relationship_id)
    if rel is None or user.id not in (rel.patient_id, rel.caregiver_id):
        raise HTTPException(404, "Care relationship not found")
    if rel.revoked_at is None:
        if rel.scope == "manage" and rel.caregiver_id and rel.patient_id in await sole_managed_dependants(db, rel.caregiver_id):
            raise HTTPException(409, "This is the only person who manages this profile. Delete the profile instead.")
        rel.revoked_at = policy.now()
        await audit.record(
            db,
            actor_id=user.id,
            patient_id=rel.patient_id,
            action="care_revoke",
            on_behalf_of=rel.patient_id if user.id != rel.patient_id else None,
        )
        await db.commit()
    return Response(status_code=204)
