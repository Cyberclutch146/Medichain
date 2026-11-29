"""Consent and access routes (Tech Spec §7): grant, revoke, list; the patient's access log; and
the doctor's view of consenting patients. Every document read still goes through core/policy.py."""

import uuid
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, Field, field_validator, model_validator
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import policy
from app.core.security import current_user, require_role
from app.db.models import AccessEvent, AccessNotification, Consent, ConsentDocument, DoctorProfile, Document, User
from app.db.session import get_session
from app.modules import audit
from app.core.security import normalize_phone
from app.modules.doctors import phone_variants
from app.modules.documents import DocumentOut, docs_out

router = APIRouter(tags=["consent"])

MAX_DAYS = 90  # [ASSUMPTION] longest single grant; a doctor needing more asks again


class ConsentIn(BaseModel):
    grantee_id: uuid.UUID | None = None
    share_code: str | None = Field(None, min_length=2, max_length=64)
    doctor_phone: str | None = Field(None, min_length=6, max_length=24)
    expires_at: datetime
    purpose: str = Field("consultation", max_length=64)
    # None shares every report, now and later; a list shares only those reports.
    document_ids: list[uuid.UUID] | None = Field(None, min_length=1)
    since_months: int | None = Field(None, ge=1, le=60)

    @model_validator(mode="after")
    def has_target(self):
        if self.grantee_id is None and not self.share_code and not self.doctor_phone:
            raise ValueError("Provide grantee_id, share_code, or doctor_phone")
        if self.document_ids is not None and self.since_months is not None:
            raise ValueError("Specify either document_ids or since_months, not both")
        return self

    @field_validator("expires_at")
    @classmethod
    def within_limits(cls, v: datetime) -> datetime:
        v, t = policy.aware(v), policy.now()
        if v <= t:
            raise ValueError("must be in the future")
        if v > t + timedelta(days=MAX_DAYS):
            raise ValueError(f"must be within {MAX_DAYS} days")
        return v


class ConsentOut(BaseModel):
    id: uuid.UUID
    patient_id: uuid.UUID
    grantee_id: uuid.UUID | None
    grantee_phone: str | None = None
    grantee_name: str | None  # so the patient can see who they shared with
    purpose: str
    all_documents: bool
    document_ids: list[uuid.UUID]
    starts_at: datetime
    expires_at: datetime
    revoked_at: datetime | None
    status: str


async def _out(db: AsyncSession, c: Consent) -> ConsentOut:
    ids = (await db.scalars(select(ConsentDocument.document_id).where(ConsentDocument.consent_id == c.id))).all()
    grantee = await db.get(User, c.grantee_id) if c.grantee_id else None
    return ConsentOut(
        id=c.id,
        patient_id=c.patient_id,
        grantee_id=c.grantee_id,
        grantee_phone=c.grantee_phone,
        grantee_name=grantee.full_name if grantee else (f"Invited ({c.grantee_phone})" if c.grantee_phone else None),
        purpose=c.purpose,
        all_documents=c.all_documents,
        document_ids=list(ids),
        starts_at=policy.aware(c.starts_at),
        expires_at=policy.aware(c.expires_at),
        revoked_at=policy.aware(c.revoked_at) if c.revoked_at else None,
        status=policy.consent_status(c),
    )


@router.post("/consents", status_code=201, response_model=ConsentOut)
async def grant_consent(body: ConsentIn, user: User = Depends(require_role("patient")), db: AsyncSession = Depends(get_session)):
    grantee: User | None = None
    grantee_phone: str | None = None

    if body.grantee_id is not None:
        grantee = await db.get(User, body.grantee_id)
        if grantee is None or not await policy.is_verified_doctor(db, grantee):
            raise HTTPException(400, "Access can only be granted to a verified doctor")
    elif body.share_code is not None:
        q = body.share_code.strip()
        prof = await db.scalar(
            select(DoctorProfile).where(
                DoctorProfile.verification_status == "verified",
                (DoctorProfile.share_code == q.upper()) | (DoctorProfile.registration_number == q),
            )
        )
        if prof is None:
            raise HTTPException(404, "No verified doctor matches that code")
        grantee = await db.get(User, prof.user_id)
        if grantee is None or not await policy.is_verified_doctor(db, grantee):
            raise HTTPException(400, "Access can only be granted to a verified doctor")
    elif body.doctor_phone is not None:
        grantee_phone = normalize_phone(body.doctor_phone)
        if len(grantee_phone) < 7:
            raise HTTPException(422, "Enter a valid phone number")
        candidates = (
            await db.scalars(
                select(User).where(User.phone.in_(phone_variants(grantee_phone)), User.deleted_at.is_(None))
            )
        ).all()
        for cand in candidates:
            if await policy.is_verified_doctor(db, cand):
                grantee = cand
                break

    selected_ids: list[uuid.UUID] | None = body.document_ids
    if selected_ids is not None:
        owned = set((await db.scalars(select(Document.id).where(Document.id.in_(selected_ids), Document.patient_id == user.id))).all())
        if owned != set(selected_ids):
            raise HTTPException(404, policy.NOT_FOUND)
    elif body.since_months is not None:
        cutoff = policy.now() - timedelta(days=30 * body.since_months)
        selected_ids = list(
            (
                await db.scalars(
                    select(Document.id).where(
                        Document.patient_id == user.id,
                        or_(
                            Document.doc_date >= cutoff.date(),
                            Document.doc_date.is_(None) & (Document.created_at >= cutoff),
                        ),
                    )
                )
            ).all()
        )
        if not selected_ids:
            raise HTTPException(400, f"No reports found in the last {body.since_months} months")
    consent = Consent(
        patient_id=user.id,
        grantee_id=grantee.id if grantee else None,
        grantee_phone=grantee_phone,
        purpose=body.purpose,
        all_documents=selected_ids is None,
        starts_at=policy.now(),
        expires_at=body.expires_at,
    )
    db.add(consent)
    await db.flush()
    db.add_all(ConsentDocument(consent_id=consent.id, document_id=d) for d in selected_ids or [])
    await audit.record(db, actor_id=user.id, patient_id=user.id, action="consent_grant", consent_id=consent.id)
    await db.commit()
    return await _out(db, consent)


@router.delete("/consents/{consent_id}", status_code=204)
async def revoke_consent(consent_id: uuid.UUID, user: User = Depends(require_role("patient")), db: AsyncSession = Depends(get_session)):
    consent = await db.get(Consent, consent_id)
    if consent is None or consent.patient_id != user.id:
        raise HTTPException(404, "Consent not found")
    if consent.revoked_at is None:  # revoking twice is harmless and logged once
        consent.revoked_at = policy.now()
        await audit.record(db, actor_id=user.id, patient_id=user.id, action="consent_revoke", consent_id=consent.id)
        await db.commit()
    return Response(status_code=204)


@router.get("/consents", response_model=list[ConsentOut])
async def list_consents(user: User = Depends(current_user), db: AsyncSession = Depends(get_session)):
    """Patients see what they granted; doctors see what was granted to them."""
    column = Consent.patient_id if user.role == "patient" else Consent.grantee_id
    rows = (await db.scalars(select(Consent).where(column == user.id).order_by(Consent.created_at.desc()))).all()
    return [await _out(db, c) for c in rows]


class AccessEventOut(BaseModel):
    ts: datetime
    action: str
    actor_id: uuid.UUID
    actor_role: str | None
    actor_name: str | None
    actor_display: str | None = None
    document_id: uuid.UUID | None
    consent_id: uuid.UUID | None
    on_behalf_of: uuid.UUID | None = None


class AccessLogOut(BaseModel):
    chain_intact: bool
    anchor_intact: bool | None = None
    latest_anchor: dict | None = None
    notifications: list[dict] = []
    anomalies: list[dict] = []
    events: list[AccessEventOut]


@router.get("/access-log", response_model=AccessLogOut)
async def access_log(
    limit: int = Query(50, ge=1, le=500),
    patient_id: uuid.UUID | None = None,
    user: User = Depends(require_role("patient")),
    db: AsyncSession = Depends(get_session),
):
    """The newest accesses to the patient's records, with a check over the whole history that it
    was not edited."""
    target, _ = await policy.resolve_patient_target(db, user, patient_id, require_manage=False)
    # shortcut: loads and re-hashes the whole history on each view, fine to a few thousand events.
    # Don't just start at the latest anchor: it checks stored hashes, so older edits would pass.
    # Upgrade: a worker verifies the full chain on a schedule and this page shows its result.
    events = await audit.events_for_patient(db, target.id)
    newest = list(reversed(events))[:limit]
    actors = {u.id: u for u in await db.scalars(select(User).where(User.id.in_({e.actor_id for e in newest})))} if newest else {}
    out = []
    for e in newest:
        actor = actors.get(e.actor_id)
        actor_name = actor.full_name if actor else None
        if e.on_behalf_of is not None:
            label = actor_name or "Caregiver"
            actor_display = f"{label}, on your behalf"
        else:
            actor_display = actor_name
        out.append(
            AccessEventOut(
                ts=policy.aware(e.ts),
                action=e.action,
                actor_id=e.actor_id,
                actor_role=actor.role if actor else None,
                actor_name=actor_name,
                actor_display=actor_display,
                document_id=e.document_id,
                consent_id=e.consent_id,
                on_behalf_of=e.on_behalf_of,
            )
        )
    anchor_ok, latest_anchor = await audit.verify_anchors(db, target.id, events)
    notifs = (
        await db.scalars(
            select(AccessNotification)
            .where(AccessNotification.patient_id == target.id)
            .order_by(AccessNotification.sent_at.desc())
            .limit(20)
        )
    ).all()
    return AccessLogOut(
        chain_intact=audit.chain_is_intact(events),
        anchor_intact=anchor_ok,
        latest_anchor={
            "merkle_root": "0x" + latest_anchor.merkle_root.hex(),
            "event_count": latest_anchor.event_count,
            "tx_hash": latest_anchor.tx_hash,
            "block": latest_anchor.block,
            "anchored_at": policy.aware(latest_anchor.anchored_at).isoformat(),
        }
        if latest_anchor
        else None,
        notifications=[
            {"id": str(n.id), "channel": n.channel, "message": n.message, "sent_at": policy.aware(n.sent_at).isoformat()}
            for n in notifs
        ],
        anomalies=audit.detect_anomalies(events),
        events=out,
    )


@router.post("/access-log/anchor", status_code=201)
async def anchor_access_log(
    patient_id: uuid.UUID | None = None,
    user: User = Depends(require_role("patient")),
    db: AsyncSession = Depends(get_session),
) -> dict:
    """Anchor the Merkle root of the patient's audit chain on DocumentRegistry."""
    target, _ = await policy.resolve_patient_target(db, user, patient_id, require_manage=False)
    anchor = await audit.anchor_patient_audit(db, target.id)
    if anchor is None:
        raise HTTPException(422, "Nothing to anchor or chain is not configured")
    return {
        "merkle_root": "0x" + anchor.merkle_root.hex(),
        "event_count": anchor.event_count,
        "tx_hash": anchor.tx_hash,
        "block": anchor.block,
        "on_chain_anchored": True,
    }


class PatientOut(BaseModel):
    id: uuid.UUID
    full_name: str | None
    access_until: datetime


@router.get("/doctor/patients", response_model=list[PatientOut])
async def doctor_patients(user: User = Depends(require_role("doctor")), db: AsyncSession = Depends(get_session)):
    if not await policy.is_verified_doctor(db, user):
        raise HTTPException(403, "Doctor verification is required")
    rows = await db.scalars(select(Consent).where(Consent.grantee_id == user.id, Consent.revoked_at.is_(None)))
    until: dict[uuid.UUID, datetime] = {}
    for c in rows:
        if policy.consent_status(c) == "active":
            until[c.patient_id] = max(until.get(c.patient_id, policy.aware(c.expires_at)), policy.aware(c.expires_at))
    patients = await db.scalars(select(User).where(User.id.in_(until)))
    return [PatientOut(id=p.id, full_name=p.full_name, access_until=until[p.id]) for p in patients]


@router.get("/doctor/patients/{patient_id}/documents", response_model=list[DocumentOut])
async def doctor_patient_documents(
    patient_id: uuid.UUID, user: User = Depends(require_role("doctor")), db: AsyncSession = Depends(get_session)
):
    if not await policy.is_verified_doctor(db, user):
        raise HTTPException(403, "Doctor verification is required")
    consents = await policy.active_consents(db, patient_id, user.id)
    if not consents:
        raise HTTPException(404, "Patient not found")
    query = select(Document).where(Document.patient_id == patient_id)
    if not any(c.all_documents for c in consents):
        shared = select(ConsentDocument.document_id).where(ConsentDocument.consent_id.in_([c.id for c in consents]))
        query = query.where(Document.id.in_(shared))
    docs = list((await db.scalars(query.order_by(Document.created_at.desc()))).all())
    await audit.record(db, actor_id=user.id, patient_id=patient_id, action="list", consent_id=consents[0].id)
    await db.commit()
    return await docs_out(db, docs)
