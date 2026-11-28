"""Append-only, hash-chained access log (Tech Spec §6): every read of patient data adds one
event; event_hash = sha256(prev_hash ‖ canonical(event)), chained per patient, so a silent
edit or deletion anywhere in the history breaks every hash after it."""

import hashlib
import json
import logging
import uuid
from collections.abc import Sequence
from datetime import UTC, datetime, timedelta

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from app.core import chain as chainlib
from app.db.models import AccessEvent, AccessNotification, AuditAnchor, Document, User

log = logging.getLogger(__name__)
GENESIS = bytes(32)
IST = timedelta(hours=5, minutes=30)
READ_ACTIONS = {"view", "download", "view_extraction", "view_summary", "view_series", "compare", "view_significance", "verify"}


def now_utc() -> datetime:
    return datetime.now(UTC)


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
        ts=now_utc(),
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

    if actor_id != patient_id and action in READ_ACTIONS:
        actor = await db.get(User, actor_id)
        patient = await db.get(User, patient_id)
        doc = await db.get(Document, document_id) if document_id else None
        actor_label = (actor.full_name if actor and actor.full_name else "A doctor" if actor and actor.role == "doctor" else "A caregiver")
        target_label = f"“{doc.title}”" if doc else "your records"
        local_ts = (_iso_dt(event.ts) + IST).strftime("%H:%M")
        msg = f"{actor_label} opened {target_label} at {local_ts}"
        db.add(
            AccessNotification(
                patient_id=patient_id,
                event_id=event.id,
                recipient_email=patient.email if patient else None,
                channel="email",
                message=msg[:300],
            )
        )
    return event


def _iso_dt(ts: datetime) -> datetime:
    return ts if ts.tzinfo else ts.replace(tzinfo=UTC)


ANCHOR_EVERY = timedelta(minutes=10)  # each anchor is a paid transaction; one per patient per 10 minutes


async def latest_anchor(db: AsyncSession, patient_id: uuid.UUID) -> AuditAnchor | None:
    return await db.scalar(
        select(AuditAnchor).where(AuditAnchor.patient_id == patient_id).order_by(AuditAnchor.anchored_at.desc(), AuditAnchor.id.desc()).limit(1)
    )


async def anchor_patient_audit(db: AsyncSession, patient_id: uuid.UUID) -> AuditAnchor | None:
    """Anchor the patient's audit-log head (TECHNICAL §7.3, leaf kind 0x02) on DocumentRegistry.
    The hash chain already commits to every earlier event, so the head is enough. Returns the
    latest anchor instead of sending a transaction when nothing changed or one is recent."""
    events = await events_for_patient(db, patient_id)
    chain = chainlib.get_chain()
    if not events or chain is None:
        return None
    leaf = chainlib.audit_head_leaf(events[-1].event_hash)
    previous = await latest_anchor(db, patient_id)
    if previous is not None and (previous.merkle_root == leaf or now_utc() - _iso_dt(previous.anchored_at) < ANCHOR_EVERY):
        return previous
    async with chainlib.relayer_lock:  # web3 blocks: off the event loop, one sender at a time
        reg = await run_in_threadpool(chain.anchor_root, leaf)
    anchor = AuditAnchor(
        patient_id=patient_id,
        merkle_root=leaf,
        event_count=len(events),
        last_event_id=events[-1].id,
        network=chain.network,
        contract=chain.contract.address,
        tx_hash=reg.tx_hash,
        block=reg.block,
    )
    db.add(anchor)
    await db.commit()
    await db.refresh(anchor)
    return anchor


async def verify_anchors(db: AsyncSession, patient_id: uuid.UUID, events: Sequence[AccessEvent]) -> tuple[bool | None, AuditAnchor | None]:
    """(True, False, or None when the chain could not be asked; latest anchor) for the history up
    to the latest anchor, checked against the database and the contract."""
    anchor = await latest_anchor(db, patient_id)
    if anchor is None:
        return None, None
    prefix = [e for e in events if e.id <= anchor.last_event_id]
    if len(prefix) != anchor.event_count or not prefix:
        return False, anchor
    recomputed = chainlib.audit_head_leaf(prefix[-1].event_hash)
    if recomputed != anchor.merkle_root:
        return False, anchor
    chain = chainlib.get_chain()
    if chain is not None:
        try:
            # A page is waiting: skip the read when the RPC budget is used up instead of queueing.
            if await run_in_threadpool(lambda: chain.root_timestamp(recomputed, wait=False)) == 0:
                return False, anchor
        except Exception as e:
            log.warning("audit anchor check skipped (%s)", type(e).__name__)
            return None, anchor  # "couldn't check" is not "verified"
    return True, anchor


def detect_anomalies(events: Sequence[AccessEvent]) -> list[dict]:
    """TS-3 rule-based anomaly flags (signals with evidence, never verdicts per AI rule R7)."""
    anomalies: list[dict] = []
    # 1. Bulk reads: >= 5 external document/file reads by one actor within 10 minutes.
    by_actor_reads: dict[uuid.UUID, list[AccessEvent]] = {}
    for e in events:
        if e.actor_id != e.patient_id and e.action in READ_ACTIONS:
            by_actor_reads.setdefault(e.actor_id, []).append(e)

    for actor_id, reads in by_actor_reads.items():
        times = sorted(((_iso_dt(r.ts), r) for r in reads), key=lambda item: (item[0], item[1].id))
        end = 0  # sorted by time, so each window's end only moves forward: one pass, not O(n²)
        for i in range(len(times)):
            end = max(end, i)
            while end < len(times) and (times[end][0] - times[i][0]).total_seconds() <= 600:
                end += 1
            window = times[i:end]
            if len(window) >= 5:
                anomalies.append(
                    {
                        "code": "bulk_read",
                        "label": "High volume of record reads in a short window",
                        "evidence": {
                            "actor_id": str(actor_id),
                            "read_count": len(window),
                            "window_start": window[0][0].isoformat(),
                            "window_end": window[-1][0].isoformat(),
                        },
                    }
                )
                break

        # 2. Off-hours access (23:00–05:00 IST) by external actors.
        for ts, ev in times:
            local = ts + IST
            if local.hour >= 23 or local.hour < 5:
                anomalies.append(
                    {
                        "code": "off_hours_access",
                        "label": "Record opened during late-night hours (23:00–05:00 IST)",
                        "evidence": {"actor_id": str(actor_id), "ts": ts.isoformat(), "local_hour": local.hour, "action": ev.action},
                    }
                )
                break

    # 3. Repeated or post-expiry read attempts.
    denied = [e for e in events if e.action == "access_denied_expired"]
    if denied:
        anomalies.append(
            {
                "code": "post_expiry_attempt",
                "label": "Access attempted after consent expired or was revoked",
                "evidence": {
                    "attempt_count": len(denied),
                    "latest_ts": _iso_dt(denied[-1].ts).isoformat(),
                    "actor_id": str(denied[-1].actor_id),
                },
            }
        )
    return anomalies


async def events_for_patient(db: AsyncSession, patient_id: uuid.UUID) -> Sequence[AccessEvent]:
    return (await db.scalars(select(AccessEvent).where(AccessEvent.patient_id == patient_id).order_by(AccessEvent.id))).all()


def chain_is_intact(events: Sequence[AccessEvent]) -> bool:
    prev = GENESIS
    for e in events:
        if e.prev_hash != prev or e.event_hash != _hash(prev, e):
            return False
        prev = e.event_hash
    return True
