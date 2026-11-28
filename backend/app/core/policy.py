"""The single authorization point (AGENTS.md §3.1): every read of a document goes through here."""

import uuid
from datetime import UTC, datetime

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import CareRelationship, Consent, ConsentDocument, DoctorProfile, Document, User

NOT_FOUND = "Document not found"  # same answer for "missing" and "not yours": existence is never revealed


def now() -> datetime:
    return datetime.now(UTC)


def aware(ts: datetime) -> datetime:
    """SQLite returns timestamps without a zone; everything is stored in UTC."""
    return ts if ts.tzinfo else ts.replace(tzinfo=UTC)


def consent_status(c: Consent) -> str:
    if c.revoked_at is not None:
        return "revoked"
    t = now()
    if aware(c.expires_at) <= t:
        return "expired"
    if c.grantee_id is None:
        return "pending"
    return "active" if aware(c.starts_at) <= t else "scheduled"


async def active_consents(db: AsyncSession, patient_id: uuid.UUID, grantee_id: uuid.UUID) -> list[Consent]:
    rows = await db.scalars(
        select(Consent).where(Consent.patient_id == patient_id, Consent.grantee_id == grantee_id, Consent.revoked_at.is_(None))
    )
    return [c for c in rows if consent_status(c) == "active"]


async def is_verified_doctor(db: AsyncSession, actor: User) -> bool:
    """A clinician may receive consent or read patient records only once verified."""
    if actor.role != "doctor":
        return False
    prof = await db.get(DoctorProfile, actor.id)
    return prof is not None and prof.verification_status == "verified"


async def active_care_relationship(
    db: AsyncSession,
    patient_id: uuid.UUID,
    caregiver_id: uuid.UUID,
    *,
    scopes: tuple[str, ...] = ("view", "manage"),
) -> CareRelationship | None:
    rows = await db.scalars(
        select(CareRelationship).where(
            CareRelationship.patient_id == patient_id,
            CareRelationship.caregiver_id == caregiver_id,
            CareRelationship.scope.in_(scopes),
            CareRelationship.revoked_at.is_(None),
            CareRelationship.accepted_at.is_not(None),
        )
    )
    t = now()
    for rel in rows:
        if aware(rel.starts_at) <= t:
            return rel
    return None


async def resolve_patient_target(
    db: AsyncSession,
    actor: User,
    patient_id: uuid.UUID | None,
    *,
    require_manage: bool = False,
) -> tuple[User, bool]:
    """Return (target_patient, is_on_behalf_of) for self or an active caregiver."""
    target_id = patient_id or actor.id
    if target_id == actor.id:
        if actor.role != "patient":
            raise HTTPException(403, "Not allowed for this role")
        return actor, False
    scopes = ("manage",) if require_manage else ("view", "manage")
    rel = await active_care_relationship(db, target_id, actor.id, scopes=scopes)
    if rel is None:
        raise HTTPException(403, "Not allowed to act for this patient")
    target = await db.get(User, target_id)
    if target is None or target.deleted_at is not None:
        raise HTTPException(404, "Patient not found")
    return target, True


async def can_read(db: AsyncSession, actor: User, document: Document) -> tuple[bool, uuid.UUID | None]:
    """(allowed, consent_id). The patient or an active caregiver reads their records; a verified
    doctor reads what an active, unrevoked, unexpired consent covers. Nobody else, admins included."""
    if document.patient_id == actor.id:
        return True, None
    if await active_care_relationship(db, document.patient_id, actor.id) is not None:
        return True, None
    if not await is_verified_doctor(db, actor):
        return False, None
    for c in await active_consents(db, document.patient_id, actor.id):
        if c.all_documents or await db.get(ConsentDocument, (c.id, document.id)):
            return True, c.id
    return False, None


async def readable_document(db: AsyncSession, actor: User, document_id: uuid.UUID) -> tuple[Document, uuid.UUID | None]:
    document = await db.get(Document, document_id)
    if document is None:
        raise HTTPException(404, NOT_FOUND)
    allowed, consent_id = await can_read(db, actor, document)
    if not allowed:
        if await is_verified_doctor(db, actor):
            prior = await db.scalar(
                select(Consent.id).where(Consent.patient_id == document.patient_id, Consent.grantee_id == actor.id).limit(1)
            )
            if prior is not None:
                from app.modules import audit

                await audit.record(
                    db,
                    actor_id=actor.id,
                    patient_id=document.patient_id,
                    document_id=document.id,
                    action="access_denied_expired",
                )
                await db.commit()
        raise HTTPException(404, NOT_FOUND)
    return document, consent_id


async def readable_scope(db: AsyncSession, actor: User, patient_id: uuid.UUID) -> tuple[set[uuid.UUID] | None, uuid.UUID | None]:
    """For reads across a patient's records (series): (document ids the actor may read, or None for
    all of them; consent_id). Same rules as can_read; 404 when the actor may read nothing."""
    if patient_id == actor.id:
        return None, None
    if await active_care_relationship(db, patient_id, actor.id) is not None:
        return None, None
    consents = await active_consents(db, patient_id, actor.id) if await is_verified_doctor(db, actor) else []
    if not consents:
        raise HTTPException(404, "Patient not found")
    for c in consents:
        if c.all_documents:
            return None, c.id
    ids = await db.scalars(select(ConsentDocument.document_id).where(ConsentDocument.consent_id.in_([c.id for c in consents])))
    return set(ids), consents[0].id
