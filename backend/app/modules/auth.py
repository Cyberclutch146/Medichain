"""Auth and profile routes (Tech Spec §7): session exchange, /me, and account rights."""

import io
import json
import re
import uuid
import zipfile
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import delete, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import crypto, storage
from app.core.policy import aware
from app.core.security import current_user, require_role
from app.db.models import (
    CareRelationship,
    ChainRegistration,
    Consent,
    ConsentDocument,
    Document,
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
    buf = io.BytesIO()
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

    return Response(
        content=buf.getvalue(),
        media_type="application/zip",
        headers={"Content-Disposition": 'attachment; filename="medichain-export.zip"', "Cache-Control": "no-store"},
    )


@router.delete("/me", status_code=204)
async def delete_me(user: User = Depends(current_user), db: AsyncSession = Depends(get_session)) -> Response:
    """Crypto-shred the user by destroying their per-patient KEK and wiping PII while keeping
    ID-only audit chain rows intact."""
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
    await db.execute(delete(UserKey).where(UserKey.user_id == user.id))

    user.email = None
    user.full_name = None
    user.phone = None
    user.has_login = False
    user.deleted_at = datetime.now(UTC)
    await audit.record(db, actor_id=user.id, patient_id=user.id, action="account_delete")
    await db.commit()

    for key in storage_keys:
        await storage.delete(key)
    return Response(status_code=204)
