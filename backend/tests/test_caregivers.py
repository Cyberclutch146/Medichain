"""Caregivers, guardian-managed dependants, policy delegation, and on_behalf_of audit formatting (A5)."""

import uuid

import pytest

from .conftest import auth, make_token
from .test_chain import confirm
from .test_consents import sign_in
from .test_extraction import make_pdf

pytestmark = pytest.mark.anyio


async def test_caregiver_invite_accept_and_on_behalf_of_audit(client):
    parent_id = str(uuid.uuid4())
    rahul_id = str(uuid.uuid4())
    stranger_id = str(uuid.uuid4())

    parent = make_token(parent_id, email=None, phone="+919800000001")
    rahul = make_token(rahul_id, email=None, phone="+919800000002")
    stranger = make_token(stranger_id)

    await sign_in(client, parent)
    await sign_in(client, rahul)
    await sign_in(client, stranger)
    await client.patch("/api/v1/me", headers=auth(rahul), json={"full_name": "Rahul"})

    # Parent invites Rahul as a manage caregiver by phone.
    inv = await client.post(
        "/api/v1/care/invites",
        headers=auth(parent),
        json={"caregiver_phone": "+91 98000 00002", "scope": "manage"},
    )
    assert inv.status_code == 201, inv.text
    rel_id = inv.json()["id"]
    assert inv.json()["status"] == "pending"

    # Before acceptance, Rahul cannot upload or view parent's documents.
    pdf = make_pdf(["HbA1c 7.2 % < 7.0"])
    before = await client.post(
        "/api/v1/documents",
        headers=auth(rahul),
        files={"file": ("parent.pdf", pdf, "application/pdf")},
        data={"title": "Parent report", "patient_id": parent_id},
    )
    assert before.status_code == 403

    # Stranger cannot accept Rahul's invite.
    assert (await client.post(f"/api/v1/care/invites/{rel_id}/accept", headers=auth(stranger))).status_code == 403

    # Rahul accepts the invite.
    acc = await client.post(f"/api/v1/care/invites/{rel_id}/accept", headers=auth(rahul))
    assert acc.status_code == 200 and acc.json()["status"] == "active"

    # Rahul uploads, reads extraction, and confirms on behalf of parent.
    up = await client.post(
        "/api/v1/documents",
        headers=auth(rahul),
        files={"file": ("parent.pdf", pdf, "application/pdf")},
        data={"title": "Parent report", "patient_id": parent_id, "doc_date": "2026-10-01"},
    )
    assert up.status_code == 201, up.text
    doc_id = up.json()["id"]

    ext = await client.get(f"/api/v1/documents/{doc_id}/extraction", headers=auth(rahul))
    assert ext.status_code == 200 and len(ext.json()["observations"]) == 1

    conf = await confirm(client, rahul, doc_id)
    assert conf.status_code == 200 and conf.json()["status"] in ("registered", "registration_pending")

    # Parent's access log records on_behalf_of and formats actor_display as "Rahul, on your behalf".
    log = (await client.get("/api/v1/access-log", headers=auth(parent))).json()
    assert log["chain_intact"] is True
    assert log["events"][0]["on_behalf_of"] == parent_id
    assert log["events"][0]["actor_display"] == "Rahul, on your behalf"

    # Revoking stops Rahul's access immediately.
    assert (await client.delete(f"/api/v1/care/relationships/{rel_id}", headers=auth(parent))).status_code == 204
    assert (await client.get(f"/api/v1/documents/{doc_id}", headers=auth(rahul))).status_code == 404


async def test_guardian_managed_dependant_and_view_only_caregiver_limits(client):
    guardian = make_token()
    view_cg = make_token()
    guardian_id = await sign_in(client, guardian)
    view_cg_id = await sign_in(client, view_cg)
    await client.patch("/api/v1/me", headers=auth(view_cg), json={"full_name": "Aunt Meena"})
    await client.patch("/api/v1/me", headers=auth(view_cg), json={"phone": "+919800000099"})

    # Guardian creates a dependant profile (no login).
    dep_res = await client.post(
        "/api/v1/care/dependants",
        headers=auth(guardian),
        json={"full_name": "Aarav Sharma", "date_of_birth": "2018-05-10", "sex_at_birth": "male", "preferred_language": "en"},
    )
    assert dep_res.status_code == 201, dep_res.text
    dep_id = dep_res.json()["patient_id"]
    assert dep_res.json()["scope"] == "manage"
    assert dep_res.json()["has_login"] is False

    # Guardian lists dependants they manage.
    rels = (await client.get("/api/v1/care/relationships", headers=auth(guardian))).json()
    assert any(r["patient_id"] == dep_id and r["scope"] == "manage" for r in rels["as_caregiver"])

    # Guardian uploads and reviews on behalf of dependant.
    pdf = make_pdf(["HbA1c 5.4 % < 5.7"])
    doc = (
        await client.post(
            "/api/v1/documents",
            headers=auth(guardian),
            files={"file": ("dep.pdf", pdf, "application/pdf")},
            data={"title": "Aarav checkup", "patient_id": dep_id},
        )
    ).json()
    assert (await client.get("/api/v1/documents", params={"patient_id": dep_id}, headers=auth(guardian))).json()[0]["id"] == doc["id"]

    # Invite view-only caregiver for the guardian's own profile -> can read, cannot upload or confirm.
    inv = (
        await client.post(
            "/api/v1/care/invites",
            headers=auth(guardian),
            json={"caregiver_phone": "+919800000099", "scope": "view"},
        )
    ).json()
    await client.post(f"/api/v1/care/invites/{inv['id']}/accept", headers=auth(view_cg))

    g_doc = (
        await client.post(
            "/api/v1/documents",
            headers=auth(guardian),
            files={"file": ("g.pdf", pdf, "application/pdf")},
            data={"title": "Guardian report"},
        )
    ).json()
    assert (await client.get(f"/api/v1/documents/{g_doc['id']}", headers=auth(view_cg))).status_code == 200
    assert (await client.post(f"/api/v1/documents/{g_doc['id']}/confirm", headers=auth(view_cg))).status_code == 403
    assert (
        await client.post(
            "/api/v1/documents",
            headers=auth(view_cg),
            files={"file": ("x.pdf", pdf, "application/pdf")},
            data={"title": "Blocked", "patient_id": guardian_id},
        )
    ).status_code == 403
