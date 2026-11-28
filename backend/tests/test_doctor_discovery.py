"""Doctor discovery by share code / registration number and invite-by-phone flow (A4)."""

import uuid

import pytest

from app.core import security

from .conftest import auth, make_token
from .test_consents import sign_in, soon
from .test_documents import upload

pytestmark = pytest.mark.anyio


async def test_patient_finds_verified_doctor_by_share_code_or_reg_no_and_grants_without_uuid(client, monkeypatch):
    monkeypatch.setattr(security, "set_supabase_role", lambda *_args: __import__("asyncio").sleep(0))

    asha = make_token()
    doc_id = str(uuid.uuid4())
    doc_tok = make_token(doc_id, role="patient")
    admin = make_token(role="admin")
    await sign_in(client, asha)
    await sign_in(client, doc_tok)
    await sign_in(client, admin)

    applied = (
        await client.post(
            "/api/v1/doctors/apply",
            headers=auth(doc_tok),
            json={"full_name": "Dr. Arvind Kulkarni", "registration_number": "MMC-44901", "council": "Maharashtra Medical Council", "specialty": "Cardiology"},
        )
    ).json()
    share_code = applied["share_code"]

    # Pending doctor does not appear in lookup.
    assert (await client.get("/api/v1/doctors/lookup", params={"code": share_code}, headers=auth(asha))).status_code == 404

    # Verify doctor as admin.
    await client.post(f"/api/v1/admin/doctors/{doc_id}/verify", headers=auth(admin))

    # Patient looks up by share code and by registration number.
    by_code = await client.get("/api/v1/doctors/lookup", params={"code": share_code.lower()}, headers=auth(asha))
    assert by_code.status_code == 200
    assert by_code.json()["user_id"] == doc_id
    assert by_code.json()["full_name"] == "Dr. Arvind Kulkarni"

    by_reg = await client.get("/api/v1/doctors/lookup", params={"code": "MMC-44901"}, headers=auth(asha))
    assert by_reg.status_code == 200 and by_reg.json()["share_code"] == share_code

    # Patient grants consent using share_code (no UUID required).
    report_id = (await upload(client, asha)).json()["id"]
    grant_res = await client.post(
        "/api/v1/consents",
        headers=auth(asha),
        json={"share_code": share_code, "expires_at": soon(7), "document_ids": [report_id]},
    )
    assert grant_res.status_code == 201, grant_res.text
    assert grant_res.json()["grantee_id"] == doc_id
    assert grant_res.json()["status"] == "active"

    # Doctor can now read the shared report.
    doc_token_upgraded = make_token(doc_id, role="doctor")
    assert (await client.get(f"/api/v1/documents/{report_id}", headers=auth(doc_token_upgraded))).status_code == 200


async def test_invite_by_phone_creates_pending_consent_and_activates_upon_doctor_verification(client, monkeypatch):
    monkeypatch.setattr(security, "set_supabase_role", lambda *_args: __import__("asyncio").sleep(0))

    asha = make_token()
    admin = make_token(role="admin")
    await sign_in(client, asha)
    await sign_in(client, admin)
    report_id = (await upload(client, asha)).json()["id"]

    # Doctor is not on MediChain yet; patient invites by phone.
    inv = await client.post(
        "/api/v1/consents",
        headers=auth(asha),
        json={"doctor_phone": "+91 98200 11223", "expires_at": soon(14)},
    )
    assert inv.status_code == 201, inv.text
    body = inv.json()
    assert body["grantee_id"] is None
    assert body["grantee_phone"] == "+919820011223"
    assert body["status"] == "pending"

    # Later, doctor signs up with that phone number and applies.
    doc_id = str(uuid.uuid4())
    doc_tok = make_token(doc_id, role="patient", email=None, phone="+919820011223")
    await sign_in(client, doc_tok)
    await client.post(
        "/api/v1/doctors/apply",
        headers=auth(doc_tok),
        json={"full_name": "Dr. Priya Sen", "registration_number": "WBMC-7712", "council": "WBMC"},
    )

    # While still pending verification, doctor cannot read.
    assert (await client.get(f"/api/v1/documents/{report_id}", headers=auth(make_token(doc_id, role="doctor")))).status_code == 404

    # Admin verifies the doctor -> pending consent activates automatically.
    await client.post(f"/api/v1/admin/doctors/{doc_id}/verify", headers=auth(admin))

    doc_verified_tok = make_token(doc_id, role="doctor", email=None, phone="+919820011223")
    assert (await client.get(f"/api/v1/documents/{report_id}", headers=auth(doc_verified_tok))).status_code == 200
    consents = (await client.get("/api/v1/consents", headers=auth(asha))).json()
    assert consents[0]["status"] == "active" and consents[0]["grantee_id"] == doc_id
