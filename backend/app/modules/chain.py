"""Web3 routes (Tech Spec §7, §9.3): confirm a document, which registers its commitment on chain,
and read what anyone needs to check a file against the chain (salt, commitment, transaction)."""

import logging
import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from app.core import chain as chainlib
from app.core import crypto
from app.core.policy import active_care_relationship, aware, readable_document
from app.core.security import current_user, require_role
from app.db.models import ChainRegistration, Document, Institution, Observation, User
from app.db.session import get_session
from app.modules import audit

router = APIRouter(prefix="/documents", tags=["chain"])
log = logging.getLogger(__name__)



class RegistrationOut(BaseModel):
    network: str
    contract: str
    tx_hash: str | None
    block: int | None
    block_time: datetime


class OnChain(BaseModel):
    registered: bool
    registrar: str | None
    timestamp: int | None


class VerificationOut(BaseModel):
    document_id: uuid.UUID
    status: str
    sha256: str
    salt: str  # hex; in the body, never a header, so it stays out of proxy logs
    commitment: str  # hex, keccak256(sha256 ‖ salt)
    issuer_verified: bool = False
    issuer_name: str | None = None
    issuer_address: str | None = None
    issued_at: datetime | None = None
    registration: RegistrationOut | None
    on_chain: OnChain | None


async def _salt(db: AsyncSession, document: Document) -> bytes:
    kek = await crypto.get_patient_kek(db, document.patient_id)
    return crypto.unwrap_key(kek, document.salt_enc)


async def _out(db: AsyncSession, document: Document, *, read_chain: bool) -> VerificationOut:
    salt = await _salt(db, document)
    c = chainlib.commitment(document.sha256, salt)
    reg = await db.scalar(select(ChainRegistration).where(ChainRegistration.document_id == document.id))
    inst = await db.get(Institution, document.issuer_inst_id) if document.issuer_inst_id else None
    on_chain = None
    chain = chainlib.get_chain() if read_chain else None
    if chain is not None:
        try:
            # A page is waiting: with the RPC budget used up, skip the live read instead of queueing.
            ok, registrar, ts = await run_in_threadpool(chain.verify, c, wait=False)
            on_chain = OnChain(registered=ok, registrar=registrar if ok else None, timestamp=ts if ok else None)
        except Exception:
            log.warning("chain read failed for document %s", document.id)
    return VerificationOut(
        document_id=document.id,
        status=document.status,
        sha256=document.sha256,
        salt=salt.hex(),
        commitment="0x" + c.hex(),
        issuer_verified=document.issuer_verified,
        issuer_name=inst.name if inst else None,
        issuer_address=document.issuer_address,
        issued_at=aware(document.issued_at) if document.issued_at else None,
        registration=RegistrationOut(
            network=reg.network, contract=reg.contract, tx_hash=reg.tx_hash, block=reg.block, block_time=aware(reg.block_time)
        )
        if reg
        else None,
        on_chain=on_chain,
    )


def _register_or_recover(chain: chainlib.Chain, c: bytes) -> chainlib.Registration:
    """If an earlier attempt landed on chain but the DB never heard back, adopt it instead of reverting."""
    ok, _, ts = chain.verify(c)
    return chainlib.Registration(tx_hash=None, block=None, block_time=ts) if ok else chain.register(c)


@router.post("/{document_id}/confirm", response_model=VerificationOut)
async def confirm_document(document_id: uuid.UUID, user: User = Depends(require_role("patient")), db: AsyncSession = Depends(get_session)):
    """The patient (or managing caregiver) confirms the report; its commitment is written on chain once.
    A chain outage leaves it `registration_pending` (never an error), and confirming again retries."""
    document, consent_id = await readable_document(db, user, document_id)
    on_behalf = False
    if document.patient_id != user.id:
        if consent_id is not None or await active_care_relationship(db, document.patient_id, user.id, scopes=("manage",)) is None:
            raise HTTPException(403, "Only the patient or a managing caregiver can confirm this report")
        on_behalf = True
    if document.status == "registered":
        return await _out(db, document, read_chain=False)
    unreviewed = await db.scalar(select(Observation.id).where(Observation.document_id == document.id, Observation.needs_review.is_(True)).limit(1))
    if unreviewed is not None:
        raise HTTPException(409, "Some values need checking before this report can be confirmed")
    # Confirming the report is the human confirmation of its values (AI rule R3).
    await db.execute(update(Observation).where(Observation.document_id == document.id).values(status="confirmed"))

    c = chainlib.commitment(document.sha256, await _salt(db, document))
    document.commitment = c
    chain = chainlib.get_chain()
    registration = None
    if chain is not None:
        try:
            async with chainlib.relayer_lock:
                registration = await run_in_threadpool(_register_or_recover, chain, c)
        except Exception:
            log.warning("chain registration failed for document %s", document.id)

    if registration is None:
        document.status = "registration_pending"
    else:
        document.status = "registered"
        db.add(
            ChainRegistration(
                document_id=document.id,
                network=chain.network,
                contract=chain.contract.address,
                tx_hash=registration.tx_hash,
                block=registration.block,
                block_time=datetime.fromtimestamp(registration.block_time, UTC),
            )
        )
    try:
        await audit.record(
            db,
            actor_id=user.id,
            patient_id=document.patient_id,
            document_id=document.id,
            action="confirm",
            on_behalf_of=document.patient_id if on_behalf else None,
        )
        await db.commit()
    except IntegrityError:
        # A second confirm (a double click) saved its registration first: answer with that one.
        await db.rollback()
        document = await db.get(Document, document_id, populate_existing=True)
    return await _out(db, document, read_chain=False)


@router.get("/{document_id}/verification", response_model=VerificationOut)
async def read_verification(document_id: uuid.UUID, user: User = Depends(current_user), db: AsyncSession = Depends(get_session)):
    """Stored commitment, salt and transaction, plus a live read of the contract."""
    document, consent_id = await readable_document(db, user, document_id)
    on_behalf = document.patient_id if (consent_id is None and user.id != document.patient_id) else None
    await audit.record(db, actor_id=user.id, patient_id=document.patient_id, document_id=document.id, action="verify", consent_id=consent_id, on_behalf_of=on_behalf)
    await db.commit()
    return await _out(db, document, read_chain=True)
