"""Lab-signed document issuance routes (B2, W1)."""

import hashlib
import os
import uuid
from datetime import UTC, date, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from app.core import chain as chainlib
from app.core import crypto, storage
from app.core.config import get_settings
from app.core.policy import aware
from app.core.security import current_user
from app.db.models import ChainRegistration, Document, Institution, InstitutionMember, PatientProfile, User
from app.db.session import get_session
from app.modules import audit, extraction
from app.modules.chain import _relayer_lock
from app.modules.doctors import normalize_phone
from app.modules.documents import DocumentOut, _sniff, doc_out

router = APIRouter(prefix="/issuer", tags=["issuer"])

# Synthetic test-only key for "MediChain Demo Lab" (B2 staging & demo). Never a real lab key.
DEMO_LAB_PRIVATE_KEY = "0x59c6995e998f97a5a0044966f0945389dc9e86dae88c7a8412f4603b6b78690d"
DEMO_LAB_ADDRESS = "0x70997970C51812dc3A010C7d01b50e0d17dc79C8"
DEMO_LAB_NAME = "MediChain Demo Lab (synthetic)"


@router.post("/documents", status_code=201, response_model=DocumentOut)
async def issue_signed_document(
    file: Annotated[UploadFile, File()],
    title: Annotated[str, Form(min_length=1, max_length=200)],
    category: Annotated[str, Form(max_length=32, pattern=r"^[a-z_]+$")] = "lab_report",
    doc_date: Annotated[date | None, Form()] = None,
    institution_id: Annotated[uuid.UUID | None, Form()] = None,
    patient_phone: Annotated[str | None, Form(max_length=24)] = None,
    abha_number: Annotated[str | None, Form(max_length=32)] = None,
    issued_at: Annotated[datetime | None, Form()] = None,
    salt_hex: Annotated[str | None, Form(max_length=66)] = None,
    signature: Annotated[str | None, Form(max_length=134)] = None,
    user: User = Depends(current_user),
    db: AsyncSession = Depends(get_session),
) -> DocumentOut:
    """Authenticated institution issuer delivers a lab-signed report to a patient by phone or ABHA."""
    memberships = (await db.scalars(select(InstitutionMember).where(InstitutionMember.user_id == user.id))).all()
    if not memberships:
        raise HTTPException(403, "Only authorized institution issuers can issue signed reports")
    if institution_id is not None:
        member = next((m for m in memberships if m.institution_id == institution_id), None)
        if member is None:
            raise HTTPException(403, "Not a member of this institution")
    else:
        member = memberships[0]
    inst = await db.get(Institution, member.institution_id)
    if inst is None or not inst.signing_address:
        raise HTTPException(400, "Institution has no configured signing address")

    patient: User | None = None
    if patient_phone:
        norm = normalize_phone(patient_phone)
        patient = await db.scalar(select(User).where(User.phone == norm, User.deleted_at.is_(None)))
    elif abha_number:
        clean_abha = "".join(ch for ch in abha_number.strip() if ch.isalnum())
        abha_digest = hashlib.sha256(clean_abha.encode("utf-8")).hexdigest()
        prof = await db.scalar(select(PatientProfile).where(PatientProfile.abha_hash == abha_digest))
        if prof is not None:
            patient = await db.get(User, prof.user_id)
    else:
        raise HTTPException(422, "Provide patient_phone or abha_number to deliver the report")

    if patient is None or patient.deleted_at is not None:
        raise HTTPException(404, "Recipient patient not found")

    limit = get_settings().max_upload_bytes
    data = await file.read(limit + 1)
    if len(data) > limit:
        raise HTTPException(413, "The file is larger than the upload limit")
    content_type = _sniff(data)
    sha256 = hashlib.sha256(data).hexdigest()

    issued_dt = aware(issued_at) if issued_at else datetime.now(UTC)
    issued_ts = int(issued_dt.timestamp())
    salt = bytes.fromhex(salt_hex.removeprefix("0x")) if salt_hex else os.urandom(32)
    if len(salt) != 32:
        raise HTTPException(422, "salt_hex must be 32 bytes")
    c = chainlib.commitment(sha256, salt)

    chain = chainlib.get_chain()
    sig_bytes: bytes | None = bytes.fromhex(signature.removeprefix("0x")) if signature else None
    if sig_bytes is None:
        if inst.signing_address.lower() == DEMO_LAB_ADDRESS.lower() and chain is not None:
            sig_bytes = chainlib.sign_issuance(DEMO_LAB_PRIVATE_KEY, chain.w3.eth.chain_id, chain.contract.address, c, issued_ts)
        else:
            raise HTTPException(422, "Lab EIP-712 signature is required")

    kek = await crypto.ensure_patient_kek(db, patient.id)
    dek = crypto.generate_key()
    ciphertext, iv = crypto.encrypt(dek, data)
    doc_id = uuid.uuid4()
    key = f"{patient.id}/{doc_id}"
    await storage.put(key, ciphertext)

    document = Document(
        id=doc_id,
        patient_id=patient.id,
        uploaded_by=user.id,
        issuer_inst_id=inst.id,
        issuer_address=inst.signing_address,
        issued_at=issued_dt,
        lab_signature="0x" + sig_bytes.hex(),
        issuer_verified=True,
        commitment=c,
        title=title,
        category=category,
        doc_date=doc_date,
        content_type=content_type,
        size_bytes=len(data),
        sha256=sha256,
        storage_key=key,
        enc_dek=crypto.wrap_key(kek, dek),
        iv=iv,
        salt_enc=crypto.wrap_key(kek, salt),
    )
    db.add(document)
    if content_type == "application/pdf":
        db.add_all(await run_in_threadpool(extraction.observations_from, document, data))

    if chain is not None:
        async with _relayer_lock:
            # Only the registry owner (a cold key the API does not hold) can allowlist a lab.
            listed = chain.contract.functions
            if not (await run_in_threadpool(listed.issuers(inst.signing_address).call) or await run_in_threadpool(listed.registrars(inst.signing_address).call)):
                raise HTTPException(409, "This lab's signing address is not on the registry's issuer list")
            reg = await run_in_threadpool(chain.register_signed, c, issued_ts, sig_bytes)
        document.status = "registered"
        db.add(
            ChainRegistration(
                document_id=document.id,
                network=chain.network,
                contract=chain.contract.address,
                tx_hash=reg.tx_hash,
                block=reg.block,
                block_time=datetime.fromtimestamp(reg.block_time, UTC),
            )
        )
    else:
        document.status = "registration_pending"

    await audit.record(db, actor_id=user.id, patient_id=patient.id, document_id=doc_id, action="issue_signed")
    await db.commit()
    await db.refresh(document)
    return await doc_out(db, document)
