"""Append-only, hash-chained access log (Tech Spec §6): every read of patient data adds one
event; event_hash = sha256(prev_hash ‖ canonical(event)), chained per patient, so a silent
edit or deletion anywhere in the history breaks every hash after it."""

import hashlib
import json
import uuid
from collections.abc import Sequence
from datetime import UTC, datetime

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import AccessEvent

GENESIS = bytes(32)


def _iso(ts: datetime) -> str:
    # SQLite hands timestamps back without a zone; they were written in UTC.
    return (ts if ts.tzinfo else ts.replace(tzinfo=UTC)).astimezone(UTC).isoformat(timespec="microseconds")


def _canonical(e: AccessEvent) -> bytes:
    fields = {
        "ts": _iso(e.ts),
        "actor_id": str(e.actor_id),
        "patient_id": str(e.patient_id),
        "document_id": str(e.document_id) if e.document_id else None,
        "action": e.action,
        "consent_id": str(e.consent_id) if e.consent_id else None,
        "on_behalf_of": str(e.on_behalf_of) if e.on_behalf_of else None,
    }
    return json.dumps(fields, sort_keys=True, separators=(",", ":")).encode()


def _hash(prev: bytes, e: AccessEvent) -> bytes:
    return hashlib.sha256(prev + _canonical(e)).digest()


async def record(
    db: AsyncSession,
    *,
    actor_id: uuid.UUID,
    patient_id: uuid.UUID,
    action: str,
    document_id: uuid.UUID | None = None,
    consent_id: uuid.UUID | None = None,
    on_behalf_of: uuid.UUID | None = None,
) -> AccessEvent:
    """Append one event to the patient's chain. The caller commits, in the same transaction as the read."""
    # Serialise appends until commit, so two concurrent reads cannot both chain onto the same head.
    dialect = db.bind.dialect.name
    if dialect == "postgresql":
        await db.execute(text("SELECT pg_advisory_xact_lock(:k)"), {"k": patient_id.int & 0x7FFFFFFFFFFFFFFF})
    elif dialect == "sqlite":
        # No advisory locks in SQLite (local dev, tests): a no-op write takes the database write
        # lock now, so a concurrent append waits for this transaction to commit before reading.
        await db.execute(text("UPDATE access_events SET id = id WHERE 0"))
    head = await db.scalar(
        select(AccessEvent.event_hash).where(AccessEvent.patient_id == patient_id).order_by(AccessEvent.id.desc()).limit(1)
    )
    event = AccessEvent(
        ts=datetime.now(UTC),
        actor_id=actor_id,
        patient_id=patient_id,
        document_id=document_id,
        action=action,
        consent_id=consent_id,
        on_behalf_of=on_behalf_of,
        prev_hash=head or GENESIS,
    )
    event.event_hash = _hash(event.prev_hash, event)
    db.add(event)
    await db.flush()
    return event


async def events_for_patient(db: AsyncSession, patient_id: uuid.UUID) -> Sequence[AccessEvent]:
    return (await db.scalars(select(AccessEvent).where(AccessEvent.patient_id == patient_id).order_by(AccessEvent.id))).all()


def chain_is_intact(events: Sequence[AccessEvent]) -> bool:
    prev = GENESIS
    for e in events:
        if e.prev_hash != prev or e.event_hash != _hash(prev, e):
            return False
        prev = e.event_hash
    return True
