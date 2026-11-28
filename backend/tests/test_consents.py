"""Consent matrix: who can read what, before, during and after a grant."""

import uuid
from datetime import UTC, datetime, timedelta

import pytest

from app.core import policy
from app.db.models import DoctorProfile
from app.db.session import SessionLocal

from .conftest import auth, make_token
from .test_documents import upload

pytestmark = pytest.mark.anyio


def soon(days: float = 7) -> str:
    return (datetime.now(UTC) + timedelta(days=days)).isoformat()


async def sign_in(client, token, *, verify_doctor: bool = True) -> str:
    body = (await client.post("/api/v1/auth/session/exchange", headers=auth(token))).json()
    if verify_doctor and body["role"] == "doctor":
        uid = uuid.UUID(body["id"])
        async with SessionLocal() as db:
            if await db.get(DoctorProfile, uid) is None:
                db.add(
                    DoctorProfile(
                        user_id=uid,
                        registration_number=f"NMC-{uid.hex[:6].upper()}",
                        council="NMC",
                        verification_status="verified",
                        verified_at=datetime.now(UTC),
                        share_code=f"DR-{uid.hex[:6].upper()}",
                    )
                )
                await db.commit()
    return body["id"]


async def grant(client, patient, doctor_id, document_ids=None, days=7):
    body = {"grantee_id": doctor_id, "expires_at": soon(days)}
    if document_ids is not None:
        body["document_ids"] = document_ids
    return await client.post("/api/v1/consents", headers=auth(patient), json=body)


@pytest.fixture
async def world(client):
    """Asha (patient) with two reports; Dr. Rao (doctor); Dr. Other (doctor); Ravi (patient)."""
    asha, rao, other, ravi = make_token(), make_token(role="doctor"), make_token(role="doctor"), make_token()
    asha_id, rao_id, other_id = await sign_in(client, asha), await sign_in(client, rao), await sign_in(client, other)
    a = (await upload(client, asha, title="September panel")).json()["id"]
    b = (await upload(client, asha, title="March panel")).json()["id"]
    return dict(client=client, asha=asha, asha_id=asha_id, rao=rao, rao_id=rao_id, other=other, other_id=other_id, ravi=ravi, a=a, b=b)


async def can_get(client, token, doc_id) -> bool:
    meta = await client.get(f"/api/v1/documents/{doc_id}", headers=auth(token))
    file = await client.get(f"/api/v1/documents/{doc_id}/file", headers=auth(token))
    assert meta.status_code == file.status_code
    return meta.status_code == 200


async def test_grant_read_revoke(world):
    c = world["client"]
    assert not await can_get(c, world["rao"], world["a"])

    r = await grant(c, world["asha"], world["rao_id"])
    assert r.status_code == 201, r.text
    consent = r.json()
    assert consent["status"] == "active" and consent["all_documents"] is True
    assert await can_get(c, world["rao"], world["a"]) and await can_get(c, world["rao"], world["b"])
    assert not await can_get(c, world["other"], world["a"])  # only the grantee
    assert not await can_get(c, world["ravi"], world["a"])

    assert (await c.delete(f"/api/v1/consents/{consent['id']}", headers=auth(world["asha"]))).status_code == 204
    assert not await can_get(c, world["rao"], world["a"])  # revocation is immediate
    assert (await c.delete(f"/api/v1/consents/{consent['id']}", headers=auth(world["asha"]))).status_code == 204  # idempotent


async def test_grant_can_be_limited_to_chosen_reports(world):
    c = world["client"]
    assert (await grant(c, world["asha"], world["rao_id"], [world["a"]])).json()["all_documents"] is False
    assert await can_get(c, world["rao"], world["a"])
    assert not await can_get(c, world["rao"], world["b"])


async def test_expired_consent_stops_access(world, monkeypatch):
    c = world["client"]
    await grant(c, world["asha"], world["rao_id"], days=1)
    assert await can_get(c, world["rao"], world["a"])
    monkeypatch.setattr(policy, "now", lambda: datetime.now(UTC) + timedelta(days=2))
    assert not await can_get(c, world["rao"], world["a"])
    listed = (await c.get("/api/v1/consents", headers=auth(world["asha"]))).json()
    assert listed[0]["status"] == "expired"


async def test_doctor_reads_are_logged_with_the_consent(world):
    c = world["client"]
    consent_id = (await grant(c, world["asha"], world["rao_id"])).json()["id"]
    await c.get(f"/api/v1/documents/{world['a']}/file", headers=auth(world["rao"]))
    log = (await c.get("/api/v1/access-log", headers=auth(world["asha"]))).json()
    assert log["chain_intact"] is True
    read = log["events"][0]  # newest first
    assert read["action"] == "download"
    assert read["actor_role"] == "doctor" and read["actor_id"] == world["rao_id"]
    assert read["consent_id"] == consent_id
    assert [e["action"] for e in log["events"]][:2] == ["download", "consent_grant"]


async def test_grant_validation(world):
    c, asha = world["client"], world["asha"]
    ravi_id = await sign_in(c, world["ravi"])
    assert (await grant(c, asha, ravi_id)).status_code == 400  # grantee must be a doctor
    assert (await grant(c, asha, str(uuid.uuid4()))).status_code == 400  # unknown user
    assert (await grant(c, asha, world["rao_id"], days=-1)).status_code == 422  # in the past
    assert (await grant(c, asha, world["rao_id"], days=120)).status_code == 422  # longer than 90 days
    ravi_doc = (await upload(c, world["ravi"])).json()["id"]
    assert (await grant(c, asha, world["rao_id"], [ravi_doc])).status_code == 404  # not her report
    assert (await grant(c, asha, world["rao_id"], [])).status_code == 422  # an empty selection is a mistake


async def test_only_the_patient_grants_and_revokes(world):
    c = world["client"]
    assert (await grant(c, world["rao"], world["other_id"])).status_code == 403
    consent_id = (await grant(c, world["asha"], world["rao_id"])).json()["id"]
    for token in (world["ravi"], world["rao"]):
        assert (await c.delete(f"/api/v1/consents/{consent_id}", headers=auth(token))).status_code in (403, 404)
    assert await can_get(c, world["rao"], world["a"])


async def test_consent_lists_for_each_side(world):
    c = world["client"]
    await grant(c, world["asha"], world["rao_id"])
    mine = (await c.get("/api/v1/consents", headers=auth(world["asha"]))).json()
    theirs = (await c.get("/api/v1/consents", headers=auth(world["rao"]))).json()
    assert len(mine) == 1 and len(theirs) == 1 and mine[0]["id"] == theirs[0]["id"]
    assert (await c.get("/api/v1/consents", headers=auth(world["other"]))).json() == []


async def test_patient_sees_the_doctors_name_on_a_consent(world):
    c = world["client"]
    await c.patch("/api/v1/me", headers=auth(world["rao"]), json={"full_name": "Dr. Meera Rao"})
    await grant(c, world["asha"], world["rao_id"])
    mine = (await c.get("/api/v1/consents", headers=auth(world["asha"]))).json()
    assert mine[0]["grantee_name"] == "Dr. Meera Rao"


async def test_access_log_is_the_patients_own(world):
    c = world["client"]
    assert (await c.get("/api/v1/access-log", headers=auth(world["rao"]))).status_code == 403


async def test_doctor_sees_consenting_patients_and_their_shared_reports(world):
    c = world["client"]
    assert (await c.get("/api/v1/doctor/patients", headers=auth(world["rao"]))).json() == []
    await grant(c, world["asha"], world["rao_id"], [world["a"]])
    patients = (await c.get("/api/v1/doctor/patients", headers=auth(world["rao"]))).json()
    assert [p["id"] for p in patients] == [world["asha_id"]]

    docs = await c.get(f"/api/v1/doctor/patients/{world['asha_id']}/documents", headers=auth(world["rao"]))
    assert [d["id"] for d in docs.json()] == [world["a"]]
    assert (await c.get(f"/api/v1/doctor/patients/{world['asha_id']}/documents", headers=auth(world["other"]))).status_code == 404
    assert (await c.get("/api/v1/doctor/patients", headers=auth(world["asha"]))).status_code == 403


async def test_access_log_returns_the_newest_events_and_checks_the_whole_chain(world):
    c = world["client"]
    for doc in (world["a"], world["b"], world["a"]):
        await c.get(f"/api/v1/documents/{doc}", headers=auth(world["asha"]))
    log = (await c.get("/api/v1/access-log", params={"limit": 2}, headers=auth(world["asha"]))).json()
    assert len(log["events"]) == 2 and log["chain_intact"] is True
    assert log["events"][0]["document_id"] == world["a"]  # newest first
    assert (await c.get("/api/v1/access-log", params={"limit": 0}, headers=auth(world["asha"]))).status_code == 422


async def test_share_code_with_since_months_window_and_purpose(client):
    asha, rao, other = make_token(), make_token(role="doctor"), make_token(role="doctor")
    await sign_in(client, asha)
    rao_id = uuid.UUID(await sign_in(client, rao))
    await sign_in(client, other)
    async with SessionLocal() as db:
        rao_prof = await db.get(DoctorProfile, rao_id)
        share_code = rao_prof.share_code

    old_date = (datetime.now(UTC) - timedelta(days=300)).date().isoformat()
    recent_date = (datetime.now(UTC) - timedelta(days=20)).date().isoformat()
    old_doc = (await upload(client, asha, title="Old panel", doc_date=old_date)).json()["id"]
    recent_doc = (await upload(client, asha, title="Recent panel", doc_date=recent_date)).json()["id"]

    # Both document_ids and since_months at once is rejected
    bad = await client.post(
        "/api/v1/consents",
        headers=auth(asha),
        json={"share_code": share_code, "expires_at": soon(1), "document_ids": [recent_doc], "since_months": 6},
    )
    assert bad.status_code == 422

    # 2-tap desk share: share last 6 months for 1 day with purpose
    res = await client.post(
        "/api/v1/consents",
        headers=auth(asha),
        json={"share_code": share_code, "expires_at": soon(1), "since_months": 6, "purpose": "OPD clinic desk"},
    )
    assert res.status_code == 201, res.text
    body = res.json()
    assert body["purpose"] == "OPD clinic desk"
    assert body["all_documents"] is False
    assert body["document_ids"] == [recent_doc]

    assert await can_get(client, rao, recent_doc)
    assert not await can_get(client, rao, old_doc)
    assert not await can_get(client, other, recent_doc)
