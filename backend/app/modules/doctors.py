"""Doctor application, admin verification queue, and clinician profile routes (A3)."""

import secrets
import uuid
from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import policy, security
from app.core.config import get_settings
from app.core.security import current_user, require_role
from app.db.models import Consent, DoctorProfile, User
from app.db.session import get_session
from app.modules import audit

router = APIRouter(tags=["doctors"])

_CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def normalize_phone(phone: str) -> str:
    return "".join(ch for ch in phone.strip() if ch.isdigit() or ch == "+")


def phone_variants(phone: str) -> list[str]:
    """Return normalized phone plus +91 / bare 10-digit variants for reliable matching."""
    norm = normalize_phone(phone)
    variants = [norm] if norm else []
    digits = norm.lstrip("+")
    if len(digits) == 10 and not norm.startswith("+"):
        variants.append(f"+91{digits}")
    elif norm.startswith("+91") and len(digits) == 12:
        variants.append(digits[2:])
    return list(dict.fromkeys(variants))


async def _claim_pending_phone_consents(db: AsyncSession, doctor: User) -> None:
    if not doctor.phone:
        return
    variants = phone_variants(doctor.phone)
    pending = (
        await db.scalars(
            select(Consent).where(
                Consent.grantee_id.is_(None),
                Consent.grantee_phone.in_(variants),
                Consent.revoked_at.is_(None),
            )
        )
    ).all()
    for c in pending:
        if policy.aware(c.expires_at) > policy.now():
            c.grantee_id = doctor.id


def _share_code() -> str:
    return "DR-" + "".join(secrets.choice(_CODE_ALPHABET) for _ in range(6))


class DoctorApplyIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    registration_number: str = Field(min_length=2, max_length=64)
    council: str = Field(min_length=2, max_length=120)
    specialty: str | None = Field(None, max_length=120)
    full_name: str | None = Field(None, min_length=1, max_length=120)


class DoctorVerifyIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    decision: Literal["verified", "rejected"] = "verified"


class DoctorProfileOut(BaseModel):
    user_id: uuid.UUID
    full_name: str | None
    registration_number: str
    council: str
    specialty: str | None
    verification_status: str
    verified_at: datetime | None
    share_code: str


def _out(prof: DoctorProfile, user: User | None) -> DoctorProfileOut:
    return DoctorProfileOut(
        user_id=prof.user_id,
        full_name=user.full_name if user else None,
        registration_number=prof.registration_number,
        council=prof.council,
        specialty=prof.specialty,
        verification_status=prof.verification_status,
        verified_at=policy.aware(prof.verified_at) if prof.verified_at else None,
        share_code=prof.share_code,
    )


@router.post("/doctors/apply", status_code=201, response_model=DoctorProfileOut)
async def apply_doctor(
    body: DoctorApplyIn,
    user: User = Depends(current_user),
    db: AsyncSession = Depends(get_session),
) -> DoctorProfileOut:
    if body.full_name:
        user.full_name = body.full_name
    prof = await db.get(DoctorProfile, user.id)
    if prof is None:
        code = _share_code()
        while await db.scalar(select(DoctorProfile.user_id).where(DoctorProfile.share_code == code)):
            code = _share_code()
        prof = DoctorProfile(
            user_id=user.id,
            registration_number=body.registration_number.strip(),
            council=body.council.strip(),
            specialty=body.specialty.strip() if body.specialty else None,
            verification_status="pending",
            share_code=code,
        )
        db.add(prof)
    else:
        prof.registration_number = body.registration_number.strip()
        prof.council = body.council.strip()
        prof.specialty = body.specialty.strip() if body.specialty else None
        prof.verification_status = "pending"
        prof.verified_at = None
        prof.verified_by = None

    if get_settings().auto_verify_doctors:
        prof.verification_status = "verified"
        prof.verified_at = policy.now()
        user.role = "doctor"
        await _claim_pending_phone_consents(db, user)

    await audit.record(db, actor_id=user.id, patient_id=user.id, action="doctor_apply")
    await db.commit()
    await db.refresh(prof)
    return _out(prof, user)


@router.get("/doctors/me", response_model=DoctorProfileOut)
async def my_doctor_profile(
    user: User = Depends(current_user),
    db: AsyncSession = Depends(get_session),
) -> DoctorProfileOut:
    prof = await db.get(DoctorProfile, user.id)
    if prof is None:
        raise HTTPException(404, "Doctor profile not found")
    return _out(prof, user)


@router.get("/doctors/lookup", response_model=DoctorProfileOut)
async def lookup_doctor(
    code: str = Query(..., min_length=2, max_length=64),
    _: User = Depends(current_user),
    db: AsyncSession = Depends(get_session),
) -> DoctorProfileOut:
    """Look up a verified doctor by share code or medical registration number (no UUIDs)."""
    q = code.strip()
    prof = await db.scalar(
        select(DoctorProfile).where(
            DoctorProfile.verification_status == "verified",
            or_(DoctorProfile.share_code == q.upper(), DoctorProfile.registration_number == q),
        )
    )
    if prof is None:
        raise HTTPException(404, "No verified doctor matches that code or registration number")
    doc_user = await db.get(User, prof.user_id)
    if doc_user is None or doc_user.deleted_at is not None:
        raise HTTPException(404, "No verified doctor matches that code or registration number")
    return _out(prof, doc_user)


@router.get("/admin/doctors", response_model=list[DoctorProfileOut])
async def list_doctor_applications(
    status: Literal["pending", "verified", "rejected"] | None = Query(None),
    _: User = Depends(require_role("admin")),
    db: AsyncSession = Depends(get_session),
) -> list[DoctorProfileOut]:
    q = select(DoctorProfile).order_by(DoctorProfile.created_at.desc())
    if status is not None:
        q = q.where(DoctorProfile.verification_status == status)
    profiles = (await db.scalars(q)).all()
    users = {u.id: u for u in await db.scalars(select(User).where(User.id.in_([p.user_id for p in profiles])))} if profiles else {}
    return [_out(p, users.get(p.user_id)) for p in profiles]


@router.post("/admin/doctors/{doctor_id}/verify", response_model=DoctorProfileOut)
async def verify_doctor(
    doctor_id: uuid.UUID,
    body: DoctorVerifyIn | None = None,
    admin: User = Depends(require_role("admin")),
    db: AsyncSession = Depends(get_session),
) -> DoctorProfileOut:
    prof = await db.get(DoctorProfile, doctor_id)
    if prof is None:
        raise HTTPException(404, "Doctor application not found")
    target = await db.get(User, doctor_id)
    if target is None or target.deleted_at is not None:
        raise HTTPException(404, "Doctor user not found")

    decision = body.decision if body is not None else "verified"
    prof.verification_status = decision
    prof.verified_at = policy.now()
    prof.verified_by = admin.id

    if decision == "verified":
        target.role = "doctor"
        await security.set_supabase_role(doctor_id, "doctor")
        await _claim_pending_phone_consents(db, target)
        action = "doctor_verify"
    else:
        action = "doctor_reject"

    await audit.record(db, actor_id=admin.id, patient_id=doctor_id, action=action)
    await db.commit()
    await db.refresh(prof)
    return _out(prof, target)
