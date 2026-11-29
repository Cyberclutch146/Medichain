"""Auth and profile routes (Tech Spec §7): session exchange, /me, and account rights."""

import hashlib
import json
import re
import tempfile
import uuid
import zipfile
from datetime import UTC, date, datetime
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Response
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import delete, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import crypto, policy, storage
from app.core.policy import aware
from app.core.security import current_user, require_role
from app.db.models import (
    AccessNotification,
    CareRelationship,
    ChainRegistration,
    Consent,
    ConsentDocument,
    DoctorInstruction,
    DoctorProfile,
    Document,
    InstitutionMember,
    Observation,
    ObservationRevision,
    PatientProfile,
    User,
    UserKey,
)
from app.db.session import get_session
from app.modules import audit
from app.modules.extraction import BY_CODE

router = APIRouter(tags=["auth"])


class Profile(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    role: str
    email: str | None
    full_name: str | None
    phone: str | None


class ProfileUpdate(BaseModel):
    # Role, id and phone can never be set here: a phone comes only from a verified sign-in or
    # POST /auth/phone/link, because invites, lab reports and doctor grants are routed by it.
    model_config = ConfigDict(extra="forbid")
    full_name: str | None = Field(None, max_length=120)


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


class PatientProfileIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    full_name: str | None = Field(None, min_length=1, max_length=120)
    date_of_birth: date | None = None
    sex_at_birth: Literal["female", "male", "other", "prefer_not_to_say"] | None = None
    preferred_language: Literal["en", "hi"] = "en"
    abha_number: str | None = Field(None, max_length=32)
    tracked_conditions: list[str] | None = None

    @field_validator("date_of_birth")
    @classmethod
    def dob_valid(cls, v: date | None) -> date | None:
        if v is not None and (v > datetime.now(UTC).date() or v < date(1900, 1, 1)):
            raise ValueError("date_of_birth must be between 1900-01-01 and today")
        return v


class PatientProfileOut(BaseModel):
    user_id: uuid.UUID
    full_name: str | None
    phone: str | None
    date_of_birth: date | None
    sex_at_birth: str | None
    preferred_language: str
    abha_number: str | None
    tracked_conditions: list[str]
    onboarding_complete: bool


async def _resolve_profile_target(
    db: AsyncSession, actor: User, patient_id: uuid.UUID | None, *, require_manage: bool
) -> tuple[User, bool]:
    target_id = patient_id or actor.id
    if target_id == actor.id:
        if actor.role != "patient":
            raise HTTPException(403, "Only patients or managing caregivers may access patient profiles")
        return actor, False
    if actor.role == "doctor":
        raise HTTPException(403, "Doctors cannot access or modify patient onboarding profiles")
    scopes = ("manage",) if require_manage else ("view", "manage")
    rel = await policy.active_care_relationship(db, target_id, actor.id, scopes=scopes)
    if rel is None:
        raise HTTPException(403, "Not allowed to access this patient profile")
    target = await db.get(User, target_id)
    if target is None or target.deleted_at is not None:
        raise HTTPException(404, "Patient not found")
    return target, True


async def _profile_out(db: AsyncSession, target: User, prof: PatientProfile | None) -> PatientProfileOut:
    abha = None
    if prof and prof.abha_number_enc is not None:
        kek = await crypto.get_patient_kek(db, target.id)
        abha = crypto.unwrap_key(kek, prof.abha_number_enc).decode("utf-8")
    dob = prof.date_of_birth if prof else None
    sex = prof.sex_at_birth if prof else None
    return PatientProfileOut(
        user_id=target.id,
        full_name=target.full_name,
        phone=target.phone,
        date_of_birth=dob,
        sex_at_birth=sex,
        preferred_language=prof.preferred_language if prof else "en",
        abha_number=abha,
        tracked_conditions=list(prof.tracked_conditions) if prof and prof.tracked_conditions else [],
        onboarding_complete=bool(target.full_name and dob and sex),
    )


@router.get("/me/profile", response_model=PatientProfileOut)
async def get_profile(
    patient_id: uuid.UUID | None = None,
    user: User = Depends(current_user),
    db: AsyncSession = Depends(get_session),
) -> PatientProfileOut:
    target, _ = await _resolve_profile_target(db, user, patient_id, require_manage=False)
    prof = await db.get(PatientProfile, target.id)
    return await _profile_out(db, target, prof)


@router.put("/me/profile", response_model=PatientProfileOut)
async def put_profile(
    body: PatientProfileIn,
    patient_id: uuid.UUID | None = None,
    user: User = Depends(current_user),
    db: AsyncSession = Depends(get_session),
) -> PatientProfileOut:
    target, on_behalf = await _resolve_profile_target(db, user, patient_id, require_manage=True)
    data = body.model_dump(exclude_unset=True)
    if "full_name" in data:
        target.full_name = data["full_name"]
    prof = await db.get(PatientProfile, target.id)
    if prof is None:
        prof = PatientProfile(user_id=target.id)
        db.add(prof)
    for field in ("date_of_birth", "sex_at_birth", "preferred_language"):
        if field in data:
            setattr(prof, field, data[field])
    if "tracked_conditions" in data and data["tracked_conditions"] is not None:
        prof.tracked_conditions = list(data["tracked_conditions"])
    if "abha_number" in data:
        if data["abha_number"]:
            clean_abha = "".join(ch for ch in data["abha_number"].strip() if ch.isalnum())
            kek = await crypto.ensure_patient_kek(db, target.id)
            prof.abha_number_enc = crypto.wrap_key(kek, data["abha_number"].strip().encode("utf-8"))
            prof.abha_hash = hashlib.sha256(clean_abha.encode("utf-8")).hexdigest()
        else:
            prof.abha_number_enc = None
            prof.abha_hash = None
    await audit.record(
        db,
        actor_id=user.id,
        patient_id=target.id,
        action="update_profile",
        on_behalf_of=target.id if on_behalf else None,
    )
    await db.commit()
    await db.refresh(prof)
    return await _profile_out(db, target, prof)


_EXT_BY_TYPE = {"application/pdf": "pdf", "image/png": "png", "image/jpeg": "jpg"}


def _safe_name(title: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9_-]+", "_", title).strip("_")
    return (cleaned or "report")[:48]


@router.get("/me/export")
async def export_me(user: User = Depends(require_role("patient")), db: AsyncSession = Depends(get_session)) -> Response:
    """Export all of the patient's decrypted original documents and confirmed observations as a zip."""
    docs = (await db.scalars(select(Document).where(Document.patient_id == user.id).order_by(Document.created_at))).all()
    obs_rows = (
        await db.scalars(
            select(Observation)
            .where(Observation.patient_id == user.id, Observation.status == "confirmed")
            .order_by(Observation.observed_at, Observation.id)
        )
    ).all()
    await audit.record(db, actor_id=user.id, patient_id=user.id, action="export")
    await db.commit()

    kek = await crypto.get_patient_kek(db, user.id) if docs else None
    # On disk past 32 MB: a patient with many 15 MB files must not exhaust the server's memory.
    buf = tempfile.SpooledTemporaryFile(max_size=32 * 2**20)
    manifest_docs = []
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for d in docs:
            ext = _EXT_BY_TYPE.get(d.content_type, "bin")
            path = f"documents/{d.id}_{_safe_name(d.title)}.{ext}"
            dek = crypto.unwrap_key(kek, d.enc_dek)
            plaintext = crypto.decrypt(dek, await storage.get(d.storage_key), d.iv)
            zf.writestr(path, plaintext)
            manifest_docs.append(
                {
                    "id": str(d.id),
                    "title": d.title,
                    "category": d.category,
                    "doc_date": d.doc_date.isoformat() if d.doc_date else None,
                    "content_type": d.content_type,
                    "size_bytes": d.size_bytes,
                    "sha256": d.sha256,
                    "status": d.status,
                    "created_at": aware(d.created_at).isoformat(),
                    "file_path": path,
                }
            )
        observations_payload = [
            {
                "id": str(o.id),
                "document_id": str(o.document_id),
                "analyte_code": o.analyte_code,
                "name": BY_CODE[o.analyte_code].name if o.analyte_code in BY_CODE else o.analyte_code,
                "value_num": o.value_num,
                "value_text": o.value_text,
                "unit": o.unit,
                "ref_text": o.ref_text,
                "ref_low": o.ref_low,
                "ref_high": o.ref_high,
                "flag": o.flag,
                "observed_at": aware(o.observed_at).isoformat(),
                "method": o.method,
                "source_page": o.source_page,
                "bbox": o.bbox,
                "user_corrected": o.user_corrected,
            }
            for o in obs_rows
        ]
        manifest = {
            "exported_at": datetime.now(UTC).isoformat(),
            "patient_id": str(user.id),
            "documents": manifest_docs,
            "confirmed_observations_count": len(observations_payload),
        }
        zf.writestr("manifest.json", json.dumps(manifest, indent=2))
        zf.writestr("observations.json", json.dumps(observations_payload, indent=2))

    buf.seek(0)

    def chunks():
        try:
            yield from iter(lambda: buf.read(2**20), b"")
        finally:
            buf.close()

    return StreamingResponse(
        chunks(),
        media_type="application/zip",
        headers={"Content-Disposition": 'attachment; filename="medichain-export.zip"', "Cache-Control": "no-store"},
    )


async def sole_managed_dependants(db: AsyncSession, manager_id: uuid.UUID) -> set[uuid.UUID]:
    """No-login profiles that only `manager_id` manages. Losing that link would leave their records
    stored with nobody able to open or delete them."""
    live = (CareRelationship.scope == "manage", CareRelationship.revoked_at.is_(None), CareRelationship.accepted_at.is_not(None))
    managed = (await db.scalars(select(CareRelationship.patient_id).where(CareRelationship.caregiver_id == manager_id, *live))).all()
    sole: set[uuid.UUID] = set()
    for dep_id in managed:
        dep = await db.get(User, dep_id)
        if dep is None or dep.has_login or dep.deleted_at is not None:
            continue
        other = await db.scalar(
            select(CareRelationship.id).where(CareRelationship.patient_id == dep_id, CareRelationship.caregiver_id != manager_id, *live)
        )
        if other is None:
            sole.add(dep_id)
    return sole


async def shred_account(db: AsyncSession, user: User) -> list[str]:
    """Crypto-shred a person: destroy their key, delete their rows and wipe PII, keeping the ID-only
    audit chain. The caller logs, commits, and only then deletes the returned storage keys."""
    docs = (await db.scalars(select(Document).where(Document.patient_id == user.id))).all()
    doc_ids = [d.id for d in docs]
    storage_keys = [d.storage_key for d in docs]

    obs_ids = (await db.scalars(select(Observation.id).where(Observation.patient_id == user.id))).all()
    if obs_ids:
        await db.execute(delete(ObservationRevision).where(ObservationRevision.observation_id.in_(obs_ids)))
        await db.execute(delete(Observation).where(Observation.id.in_(obs_ids)))

    consent_ids = (
        await db.scalars(select(Consent.id).where(or_(Consent.patient_id == user.id, Consent.grantee_id == user.id)))
    ).all()
    if consent_ids or doc_ids:
        conds = []
        if consent_ids:
            conds.append(ConsentDocument.consent_id.in_(consent_ids))
        if doc_ids:
            conds.append(ConsentDocument.document_id.in_(doc_ids))
        await db.execute(delete(ConsentDocument).where(or_(*conds)))
    if consent_ids:
        await db.execute(delete(Consent).where(Consent.id.in_(consent_ids)))
    if doc_ids:
        await db.execute(delete(ChainRegistration).where(ChainRegistration.document_id.in_(doc_ids)))
        await db.execute(delete(Document).where(Document.id.in_(doc_ids)))

    await db.execute(delete(CareRelationship).where(or_(CareRelationship.patient_id == user.id, CareRelationship.caregiver_id == user.id)))
    await db.execute(delete(PatientProfile).where(PatientProfile.user_id == user.id))
    await db.execute(delete(DoctorProfile).where(DoctorProfile.user_id == user.id))
    await db.execute(delete(InstitutionMember).where(InstitutionMember.user_id == user.id))
    # Receipts hold the patient's email and report titles in plain text; doctors' notes hold
    # clinical text (their voice notes are under the key destroyed above, and their blobs go too).
    await db.execute(delete(AccessNotification).where(AccessNotification.patient_id == user.id))
    notes = (await db.scalars(select(DoctorInstruction).where(DoctorInstruction.patient_id == user.id))).all()
    storage_keys += [n.audio_storage_key for n in notes if n.audio_storage_key]
    await db.execute(delete(DoctorInstruction).where(DoctorInstruction.patient_id == user.id))
    await db.execute(delete(UserKey).where(UserKey.user_id == user.id))

    user.email = None
    user.full_name = None
    user.phone = None
    user.has_login = False
    user.deleted_at = datetime.now(UTC)
    return storage_keys


@router.delete("/me", status_code=204)
async def delete_me(user: User = Depends(current_user), db: AsyncSession = Depends(get_session)) -> Response:
    """Crypto-shred the user by destroying their per-patient KEK and wiping PII while keeping
    ID-only audit chain rows intact."""
    # Refuse, rather than silently delete a child's records along with the parent's.
    if await sole_managed_dependants(db, user.id):
        raise HTTPException(409, "Delete the profiles only you manage before deleting your account")

    storage_keys = await shred_account(db, user)
    await audit.record(db, actor_id=user.id, patient_id=user.id, action="account_delete")
    await db.commit()

    for key in storage_keys:
        await storage.delete(key)
    return Response(status_code=204)
