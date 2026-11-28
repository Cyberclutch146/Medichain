"""Merkle audit anchoring, tamper detection, read notifications, and TS-3 anomaly flags (B6)."""

import uuid
from datetime import UTC, datetime, timedelta

import pytest

from app.core import chain as chainlib
from app.core import policy
from app.db.models import AccessEvent
from app.db.session import SessionLocal
from app.modules import audit

from .conftest import auth, make_token
from .test_consents import grant, sign_in
from .test_contract import local_chain
from .test_documents import upload

pytestmark = pytest.mark.anyio


@pytest.fixture
def evm(monkeypatch):
    chain, *_ = local_chain()
    monkeypatch.setattr(chainlib, "get_chain", lambda: chain)
    return chain


async def test_merkle_root_anchoring_catches_tampered_chain_rewrite(client, evm):
    asha, rao = make_token(), make_token(role="doctor")
    await sign_in(client, asha)
    rao_id = await sign_in(client, rao)
    await client.patch("/api/v1/me", headers=auth(rao), json={"full_name": "Dr. Meera Rao"})

    doc = (await upload(client, asha, title="HbA1c Sept")).json()
    await grant(client, asha, rao_id)
    assert (await client.get(f"/api/v1/documents/{doc['id']}", headers=auth(rao))).status_code == 200

    # Anchor the patient's audit Merkle root on-chain.
    anchor_res = await client.post("/api/v1/access-log/anchor", headers=auth(asha))
    assert anchor_res.status_code == 201, anchor_res.text
    anchor = anchor_res.json()
    assert anchor["merkle_root"].startswith("0x")
    assert anchor["on_chain_anchored"] is True

    log_ok = (await client.get("/api/v1/access-log", headers=auth(asha))).json()
    assert log_ok["chain_intact"] is True
    assert log_ok["anchor_intact"] is True
    assert any("Dr. Meera Rao opened" in n["message"] for n in log_ok["notifications"])

    # Even if an attacker edits an earlier row AND recomputes every subsequent event_hash
    # locally, the anchored on-chain Merkle root catches the tampering!
    async with SessionLocal() as db:
        asha_uuid = uuid.UUID((await client.get("/api/v1/me", headers=auth(asha))).json()["id"])
        events = list(await audit.events_for_patient(db, asha_uuid))
        events[0].action = "tampered_action"
        prev = audit.GENESIS
        for e in events:
            e.prev_hash = prev
            e.event_hash = audit._hash(prev, e)
            prev = e.event_hash
        await db.commit()

    log_bad = (await client.get("/api/v1/access-log", headers=auth(asha))).json()
    assert log_bad["chain_intact"] is True  # local chain alone was rewritten consistently
    assert log_bad["anchor_intact"] is False  # caught against the on-chain anchored root!


async def test_ts3_anomaly_flags_for_bulk_off_hours_and_post_expiry_reads(client, monkeypatch):
    asha, rao = make_token(), make_token(role="doctor")
    await sign_in(client, asha)
    rao_id = await sign_in(client, rao)
    await grant(client, asha, rao_id, days=1)

    docs = [(await upload(client, asha, title=f"Panel {i}")).json()["id"] for i in range(5)]

    # Simulate off-hours (01:30 IST = 20:00 UTC) bulk reads by Dr. Rao.
    off_hours = datetime(2026, 11, 20, 20, 0, tzinfo=UTC)
    monkeypatch.setattr(audit, "now_utc", lambda: off_hours)
    for d in docs:
        assert (await client.get(f"/api/v1/documents/{d}", headers=auth(rao))).status_code == 200

    # Expire the consent and attempt a post-expiry read.
    monkeypatch.setattr(policy, "now", lambda: datetime.now(UTC) + timedelta(days=5))
    monkeypatch.setattr(audit, "now_utc", lambda: datetime.now(UTC) + timedelta(days=5))
    assert (await client.get(f"/api/v1/documents/{docs[0]}", headers=auth(rao))).status_code == 404

    log = (await client.get("/api/v1/access-log", headers=auth(asha))).json()
    codes = {a["code"] for a in log["anomalies"]}
    assert "bulk_read" in codes
    assert "off_hours_access" in codes
    assert "post_expiry_attempt" in codes
