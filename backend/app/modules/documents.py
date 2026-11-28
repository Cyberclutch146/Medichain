"""Encrypted document routes (Tech Spec §5, §7): upload, list, metadata and the original file."""

import hashlib
import os
import uuid
from datetime import date, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, Header, HTTPException, Response, UploadFile
from pydantic import BaseModel, ConfigDict, field_validator
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from app.core import crypto, storage
from app.core.config import get_settings
from app.core.policy import aware, readable_document, resolve_patient_target
from app.core.security import current_user, require_role
from app.db.models import ChainRegistration, ConsentDocument, Document, Institution, Observation, ObservationRevision, User
from app.db.session import get_session
from app.modules import audit, classifier, extraction, forensics, ocr
from app.modules.institutions import resolve_institution

router = APIRouter(prefix="/documents", tags=["documents"])

# Identified by their first bytes, never by file name or the client's Content-Type.
SIGNATURES = {b"%PDF-": "application/pdf", b"\x89PNG\r\n\x1a\n": "image/png", b"\xff\xd8\xff": "image/jpeg"}


class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    title: str
    category: str
    doc_date: date | None
    content_type: str
    size_bytes: int
    sha256: str
    status: str
    issuer_inst_id: uuid.UUID | None = None
    issuer_name: str | None = None
    issuer_verified: bool = False
    issuer_address: str | None = None
    issued_at: datetime | None = None
    forensic_signals: list[dict] = []
    trust_state: str = "pending"
    created_at: datetime

    @field_validator("created_at")
    @classmethod
    def utc(cls, v: datetime) -> datetime:
        return aware(v)  # SQLite drops the zone; clients must not read UTC as local time


class DocumentIssuerIn(BaseModel):
    issuer_inst_id: uuid.UUID | None = None
    issuer_name: str | None = None


def trust_state_for(d: Document) -> str:
    if d.issuer_verified:
        return "lab_signed"
    if d.forensic_signals:
        return "signs_of_editing"
    if d.status == "registered":
        return "unchanged_since_upload"
    return "pending"


async def docs_out(db: AsyncSession, docs: list[Document]) -> list[DocumentOut]:
    inst_ids = {d.issuer_inst_id for d in docs if d.issuer_inst_id is not None}
    insts = (
        {i.id: i.name for i in await db.scalars(select(Institution).where(Institution.id.in_(inst_ids)))}
        if inst_ids
        else {}
    )
    out = []
    for d in docs:
        item = DocumentOut.model_validate(d)
        item.issuer_name = insts.get(d.issuer_inst_id) if d.issuer_inst_id else None
        item.forensic_signals = list(d.forensic_signals or [])
        item.trust_state = trust_state_for(d)
        out.append(item)
    return out


async def doc_out(db: AsyncSession, doc: Document) -> DocumentOut:
    return (await docs_out(db, [doc]))[0]


def _sniff(data: bytes) -> str:
    for magic, content_type in SIGNATURES.items():
        if data.startswith(magic):
            return content_type
    raise HTTPException(400, "Only PDF, PNG or JPEG reports are accepted")


@router.post("", status_code=201, response_model=DocumentOut)
async def upload_document(
    file: Annotated[UploadFile, File()],
    title: Annotated[str, Form(min_length=1, max_length=200)],
    category: Annotated[str, Form(max_length=32, pattern=r"^[a-z_]+$")] = "lab_report",
    doc_date: Annotated[date | None, Form()] = None,
    patient_id: Annotated[uuid.UUID | None, Form()] = None,
    issuer_inst_id: Annotated[uuid.UUID | None, Form()] = None,
    issuer_name: Annotated[str | None, Form(max_length=200)] = None,
    client_sha256: Annotated[str | None, Header(alias="X-Content-SHA256")] = None,
    user: User = Depends(current_user),
    db: AsyncSession = Depends(get_session),
) -> DocumentOut:
    target, on_behalf = await resolve_patient_target(db, user, patient_id, require_manage=True)
    limit = get_settings().max_upload_bytes
    data = await file.read(limit + 1)
    if len(data) > limit:
        raise HTTPException(413, "The file is larger than the upload limit")
    content_type = _sniff(data)
    sha256 = hashlib.sha256(data).hexdigest()
    if client_sha256 is not None and client_sha256.lower() != sha256:
        raise HTTPException(400, "The file changed in transit: its SHA-256 does not match X-Content-SHA256")

    classified = await classifier.verify_medical_document(db, data=data, content_type=content_type)
    resolved_category = classified.document_type if (classified and category == "lab_report") else category
    resolved_inst = await resolve_institution(db, issuer_inst_id, issuer_name)

    kek = await crypto.ensure_patient_kek(db, target.id)
    dek = crypto.generate_key()
    ciphertext, iv = crypto.encrypt(dek, data)
    doc_id = uuid.uuid4()
    key = f"{target.id}/{doc_id}"
    await storage.put(key, ciphertext)  # blob first: a failed DB write leaves an orphan blob, never a dangling row

    document = Document(
        id=doc_id,
        patient_id=target.id,
        uploaded_by=user.id,
        issuer_inst_id=resolved_inst,
        title=title,
        category=resolved_category,
        doc_date=doc_date,
        content_type=content_type,
        size_bytes=len(data),
        sha256=sha256,
        storage_key=key,
        enc_dek=crypto.wrap_key(kek, dek),
        iv=iv,
        salt_enc=crypto.wrap_key(kek, os.urandom(32)),
    )
    # Match patient-uploaded copies of a file to an existing lab-signed issuance by SHA-256.
    matched = await db.scalar(
        select(Document)
        .where(Document.sha256 == sha256, Document.issuer_verified.is_(True))
        .order_by(Document.created_at.asc())
        .limit(1)
    )
    if matched is not None:
        document.issuer_inst_id = document.issuer_inst_id or matched.issuer_inst_id
        document.issuer_address = matched.issuer_address
        document.issued_at = matched.issued_at
        document.lab_signature = matched.lab_signature
        document.issuer_verified = True
        document.matched_issuance_id = matched.id
    db.add(document)
    if content_type == "application/pdf":
        if not document.issuer_verified:
            document.forensic_signals = forensics.analyze_pdf(data)
        # pdfplumber is CPU-bound: in a thread, so one big PDF doesn't stall every other request
        db.add_all(await run_in_threadpool(extraction.observations_from, document, data))
    if (content_type in ("image/png", "image/jpeg") or document.extraction_status == "manual") and document.category == "lab_report":
        db.add_all(await ocr.extract_scan_observations(db, document, data, data_class="phi"))
    await audit.record(
        db,
        actor_id=user.id,
        patient_id=target.id,
        document_id=doc_id,
        action="upload",
        on_behalf_of=target.id if on_behalf else None,
    )
    await db.commit()
    await db.refresh(document)
    return await doc_out(db, document)


@router.delete("/{document_id}", status_code=204)
async def delete_document(
    document_id: uuid.UUID,
    user: User = Depends(current_user),
    db: AsyncSession = Depends(get_session),
) -> Response:
    document, consent_id = await readable_document(db, user, document_id)
    if consent_id is not None:
        raise HTTPException(403, "Only the patient or a managing caregiver can delete this report")
    _, on_behalf = await resolve_patient_target(db, user, document.patient_id, require_manage=True)

    obs_ids = select(Observation.id).where(Observation.document_id == document.id)
    await db.execute(delete(ObservationRevision).where(ObservationRevision.observation_id.in_(obs_ids)))
    await db.execute(delete(Observation).where(Observation.document_id == document.id))
    await db.execute(delete(ChainRegistration).where(ChainRegistration.document_id == document.id))
    await db.execute(delete(ConsentDocument).where(ConsentDocument.document_id == document.id))
    storage_key = document.storage_key
    patient_id = document.patient_id
    await db.delete(document)
    await audit.record(
        db,
        actor_id=user.id,
        patient_id=patient_id,
        document_id=document_id,
        action="delete",
        on_behalf_of=patient_id if on_behalf else None,
    )
    await db.commit()
    await storage.delete(storage_key)
    return Response(status_code=204)


@router.patch("/{document_id}/issuer", response_model=DocumentOut)
async def confirm_document_issuer(
    document_id: uuid.UUID,
    body: DocumentIssuerIn,
    user: User = Depends(current_user),
    db: AsyncSession = Depends(get_session),
) -> DocumentOut:
    document, consent_id = await readable_document(db, user, document_id)
    if consent_id is not None:
        raise HTTPException(403, "Only the patient or a managing caregiver can confirm the issuing lab")
    _, on_behalf = await resolve_patient_target(db, user, document.patient_id, require_manage=True)
    document.issuer_inst_id = await resolve_institution(db, body.issuer_inst_id, body.issuer_name)
    await audit.record(
        db,
        actor_id=user.id,
        patient_id=document.patient_id,
        document_id=document.id,
        action="confirm_issuer",
        on_behalf_of=document.patient_id if on_behalf else None,
    )
    await db.commit()
    await db.refresh(document)
    return await doc_out(db, document)


@router.get("", response_model=list[DocumentOut])
async def list_documents(
    patient_id: uuid.UUID | None = None,
    user: User = Depends(current_user),
    db: AsyncSession = Depends(get_session),
):
    target, on_behalf = await resolve_patient_target(db, user, patient_id, require_manage=False)
    docs = list((await db.scalars(select(Document).where(Document.patient_id == target.id).order_by(Document.created_at.desc()))).all())
    await audit.record(
        db,
        actor_id=user.id,
        patient_id=target.id,
        action="list",
        on_behalf_of=target.id if on_behalf else None,
    )
    await db.commit()
    return await docs_out(db, docs)


@router.get("/{document_id}", response_model=DocumentOut)
async def read_document(document_id: uuid.UUID, user: User = Depends(current_user), db: AsyncSession = Depends(get_session)) -> DocumentOut:
    document, consent_id = await readable_document(db, user, document_id)
    on_behalf = document.patient_id if (consent_id is None and user.id != document.patient_id) else None
    await audit.record(db, actor_id=user.id, patient_id=document.patient_id, document_id=document.id, action="view", consent_id=consent_id, on_behalf_of=on_behalf)
    await db.commit()
    return await doc_out(db, document)


@router.get("/{document_id}/file")
async def read_file(document_id: uuid.UUID, user: User = Depends(current_user), db: AsyncSession = Depends(get_session)) -> Response:
    """The exact original bytes: no transforms, no content-encoding, never cached."""
    document, consent_id = await readable_document(db, user, document_id)
    on_behalf = document.patient_id if (consent_id is None and user.id != document.patient_id) else None
    # The read is logged and committed before any byte leaves: no audit row, no file.
    await audit.record(db, actor_id=user.id, patient_id=document.patient_id, document_id=document.id, action="download", consent_id=consent_id, on_behalf_of=on_behalf)
    await db.commit()
    kek = await crypto.get_patient_kek(db, document.patient_id)
    dek = crypto.unwrap_key(kek, document.enc_dek)
    plaintext = crypto.decrypt(dek, await storage.get(document.storage_key), document.iv)
    return Response(plaintext, media_type=document.content_type, headers={"Cache-Control": "no-store"})


@router.get("/{document_id}/forensics")
async def read_forensics(document_id: uuid.UUID, user: User = Depends(current_user), db: AsyncSession = Depends(get_session)) -> dict:
    """TS-1 structural forensics signals with evidence (non-verdict per AI rule R7)."""
    document, consent_id = await readable_document(db, user, document_id)
    on_behalf = document.patient_id if (consent_id is None and user.id != document.patient_id) else None
    await audit.record(
        db,
        actor_id=user.id,
        patient_id=document.patient_id,
        document_id=document.id,
        action="view_forensics",
        consent_id=consent_id,
        on_behalf_of=on_behalf,
    )
    await db.commit()
    return {
        "document_id": str(document.id),
        "trust_state": trust_state_for(document),
        "signals": list(document.forensic_signals or []),
        "disclaimer": "Structural indicators only — not a verdict on document authenticity.",
    }
