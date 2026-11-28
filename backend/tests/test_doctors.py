"""Doctor application, admin verification queue, and verified-only policy enforcement (A3)."""

import uuid

import pytest

from app.core import policy, security
from app.db.models import Document, User
from app.db.session import SessionLocal
from app.modules import audit

from .conftest import auth, make_token
from .test_consents import grant, sign_in
from .test_documents import upload

pytestmark = pytest.mark.anyio


async def test_doctor_apply_and_admin_verify_updates_role_and_audit(client, monkeypatch):
    calls: list[tuple[uuid.UUID, str]] = []

    async def fake_set_role(user_id: uuid.UUID, role: str) -> None:
        calls.append((user_id, role))

    monkeypatch.setattr(security, "set_supabase_role", fake_set_role)

    applicant_id = str(uuid.uuid4())
    applicant = make_token(applicant_id, role="patient")
    admin = make_token(role="admin")
    await sign_in(client, applicant)
    await sign_in(client, admin)

    # Apply as a doctor -> creates pending doctor_profiles row.
    r = await client.post(
        "/api/v1/doctors/apply",
        headers=auth(applicant),
        json={
            "full_name": "Dr. Kavita Nair",
            "registration_number": "KMC-90812",
            "council": "Karnataka Medical Council",
            "specialty": "Internal Medicine",
        },
    )
    assert r.status_code == 201, r.text
    prof = r.json()
    assert prof["verification_status"] == "pending"
    assert prof["share_code"].startswith("DR-")
    assert prof["verified_at"] is None

    # Non-admins cannot view queue or verify.
    assert (await client.get("/api/v1/admin/doctors", headers=auth(applicant))).status_code == 403
    assert (await client.post(f"/api/v1/admin/doctors/{applicant_id}/verify", headers=auth(applicant))).status_code == 403

    # Admin sees pending application and verifies it.
    queue = (await client.get("/api/v1/admin/doctors", params={"status": "pending"}, headers=auth(admin))).json()
    assert [d["user_id"] for d in queue] == [applicant_id]

    verified = await client.post(f"/api/v1/admin/doctors/{applicant_id}/verify", headers=auth(admin))
    assert verified.status_code == 200
    assert verified.json()["verification_status"] == "verified"
    assert verified.json()["verified_at"] is not None
    assert calls == [(uuid.UUID(applicant_id), "doctor")]

    # Audit event was recorded for the verification.
    async with SessionLocal() as db:
        events = await audit.events_for_patient(db, uuid.UUID(applicant_id))
        assert [e.action for e in events] == ["doctor_apply", "doctor_verify"]
        assert audit.chain_is_intact(events) is True
        u = await db.get(User, uuid.UUID(applicant_id))
        assert u is not None and u.role == "doctor"


async def test_unverified_pending_and_rejected_doctors_are_refused_consent_and_reads(client):
    asha = make_token()
    unverified_doc = make_token(role="doctor")  # JWT has doctor role, but no verified doctor_profiles row
    pending_doc_id = str(uuid.uuid4())
    pending_doc = make_token(pending_doc_id, role="doctor")
    admin = make_token(role="admin")

    await sign_in(client, asha)
    unverified_id = await sign_in(client, unverified_doc, verify_doctor=False)
    await sign_in(client, pending_doc, verify_doctor=False)
    await sign_in(client, admin)

    await client.post(
        "/api/v1/doctors/apply",
        headers=auth(pending_doc),
        json={"registration_number": "NMC-5511", "council": "NMC"},
    )
    doc_id = (await upload(client, asha)).json()["id"]

    # POST /consents refuses both unverified and pending doctors.
    assert (await grant(client, asha, unverified_id)).status_code == 400
    assert (await grant(client, asha, pending_doc_id)).status_code == 400

    # Even if a consent row existed, policy.can_read() refuses unverified/pending/rejected doctors.
    assert (await client.get("/api/v1/doctor/patients", headers=auth(unverified_doc))).status_code == 403
    assert (await client.get(f"/api/v1/documents/{doc_id}", headers=auth(unverified_doc))).status_code == 404

    # Reject pending_doc and verify policy refuses.
    rej = await client.post(
        f"/api/v1/admin/doctors/{pending_doc_id}/verify",
        headers=auth(admin),
        json={"decision": "rejected"},
    )
    assert rej.status_code == 200 and rej.json()["verification_status"] == "rejected"
    assert (await grant(client, asha, pending_doc_id)).status_code == 400

    async with SessionLocal() as db:
        doc_row = await db.get(Document, uuid.UUID(doc_id))
        actor = await db.get(User, uuid.UUID(pending_doc_id))
        assert doc_row is not None and actor is not None
        assert await policy.can_read(db, actor, doc_row) == (False, None)


async def test_auto_verify_doctors_connects_share_code_immediately(client, monkeypatch):
    from app.core.config import get_settings

    monkeypatch.setenv("AUTO_VERIFY_DOCTORS", "true")
    get_settings.cache_clear()
    try:
        doc_tok = make_token()
        asha = make_token()
        applied = await client.post(
            "/api/v1/doctors/apply",
            headers=auth(doc_tok),
            json={"full_name": "Dr. Ani Agarwal", "registration_number": "456", "council": "NMC"},
        )
        assert applied.status_code == 201, applied.text
        prof = applied.json()
        assert prof["verification_status"] == "verified"

        found = await client.get("/api/v1/doctors/lookup", params={"code": prof["share_code"]}, headers=auth(asha))
        assert found.status_code == 200, found.text
        assert found.json()["share_code"] == prof["share_code"]
    finally:
        monkeypatch.delenv("AUTO_VERIFY_DOCTORS", raising=False)
        get_settings.cache_clear()


def test_auto_verify_doctors_is_refused_outside_a_local_sqlite_demo():
    from app import dev
    from app.core.config import Settings

    with pytest.raises(RuntimeError, match="AUTO_VERIFY_DOCTORS"):
        dev.check_settings(Settings(database_url="postgresql+asyncpg://db.example.test/medichain", auto_verify_doctors=True))
