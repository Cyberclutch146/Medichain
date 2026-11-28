import hashlib
import uuid
from pathlib import Path

import pytest

from app.core.config import get_settings
from app.modules import audit

from .conftest import auth, make_token

pytestmark = pytest.mark.anyio

PDF = b"%PDF-1.7\n1 0 obj << >> endobj\nGlycemic panel, synthetic\n%%EOF"
PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64


async def upload(client, token, data=PDF, name="panel.pdf", headers=None, **form):
    return await client.post(
        "/api/v1/documents",
        headers={**auth(token), **(headers or {})},
        files={"file": (name, data, "application/pdf")},
        data={"title": "Glycemic panel", **form},
    )


async def test_patient_uploads_and_reads_back_the_exact_bytes(client):
    asha = make_token()
    r = await upload(client, asha, doc_date="2026-09-04", category="lab_report")
    assert r.status_code == 201, r.text
    assert r.json()["created_at"].endswith(("Z", "+00:00"))  # UTC, never a bare local-looking time
    doc = r.json()
    assert doc["status"] == "uploaded"
    assert doc["sha256"] == hashlib.sha256(PDF).hexdigest()
    assert doc["doc_date"] == "2026-09-04"

    f = await client.get(f"/api/v1/documents/{doc['id']}/file", headers=auth(asha))
    assert f.status_code == 200
    assert f.content == PDF
    assert f.headers["content-type"] == "application/pdf"
    assert "content-encoding" not in f.headers


async def test_stored_blob_is_ciphertext(client):
    doc = (await upload(client, make_token())).json()
    blobs = list(Path(get_settings().storage_dir).rglob(doc["id"]))
    assert len(blobs) == 1
    stored = blobs[0].read_bytes()
    assert b"Glycemic" not in stored and b"%PDF" not in stored


async def test_images_are_accepted(client):
    r = await upload(client, make_token(), data=PNG, name="scan.png")
    assert r.status_code == 201 and r.json()["content_type"] == "image/png"


async def test_upload_is_checked_by_content_not_by_name(client):
    r = await upload(client, make_token(), data=b"MZ\x90\x00 not a report", name="report.pdf")
    assert r.status_code == 400
    assert r.json()["error"]["code"] == "bad_request"


async def test_oversized_upload_is_rejected(client, monkeypatch):
    monkeypatch.setattr(get_settings(), "max_upload_bytes", len(PDF) - 1)
    assert (await upload(client, make_token())).status_code == 413


async def test_client_hash_must_match(client):
    ok = await upload(client, make_token(), headers={"X-Content-SHA256": hashlib.sha256(PDF).hexdigest()})
    assert ok.status_code == 201
    bad = await upload(client, make_token(), headers={"X-Content-SHA256": "0" * 64})
    assert bad.status_code == 400


async def test_only_patients_upload(client):
    assert (await upload(client, make_token(role="lab"))).status_code == 403
    assert (await upload(client, make_token(role="doctor"))).status_code == 403


async def test_list_shows_only_my_documents(client):
    asha, ravi = make_token(), make_token()
    await upload(client, asha)
    await upload(client, asha)
    await upload(client, ravi)
    mine = (await client.get("/api/v1/documents", headers=auth(asha))).json()
    assert len(mine) == 2


@pytest.mark.parametrize("path", ["", "/file"])
async def test_others_cannot_see_a_document_or_learn_it_exists(client, path):
    doc = (await upload(client, make_token())).json()
    for stranger in (make_token(), make_token(role="doctor"), make_token(role="admin")):
        r = await client.get(f"/api/v1/documents/{doc['id']}{path}", headers=auth(stranger))
        assert r.status_code == 404
    missing = await client.get(f"/api/v1/documents/{uuid.uuid4()}{path}", headers=auth(make_token()))
    assert missing.status_code == 404
    assert r.json()["error"]["message"] == missing.json()["error"]["message"]


async def test_every_read_is_written_to_the_hash_chained_audit_log(client):
    sub = str(uuid.uuid4())
    asha = make_token(sub)
    doc = (await upload(client, asha)).json()
    await client.get(f"/api/v1/documents/{doc['id']}", headers=auth(asha))
    await client.get(f"/api/v1/documents/{doc['id']}/file", headers=auth(asha))

    from app.db.session import SessionLocal

    async with SessionLocal() as db:
        events = await audit.events_for_patient(db, uuid.UUID(sub))
    assert [e.action for e in events] == ["upload", "view", "download"]
    assert all(str(e.document_id) == doc["id"] for e in events)
    assert audit.chain_is_intact(events)

    events[1].action = "edited later"
    assert not audit.chain_is_intact(events)


async def test_no_phi_reaches_the_logs(client, caplog):
    import logging

    caplog.set_level(logging.DEBUG)
    asha = make_token(email="asha.sharma@example.com")
    doc = (await upload(client, asha, title="Asha Sharma HbA1c 7.4")).json()
    await client.get(f"/api/v1/documents/{doc['id']}/file", headers=auth(asha))
    await upload(client, asha, data=b"not a report", title="Asha Sharma bad upload")  # an error path too
    for secret in ("Asha Sharma", "asha.sharma@example.com", "HbA1c 7.4", "Glycemic panel, synthetic"):
        assert secret not in caplog.text


async def test_patient_can_delete_own_document_and_strangers_cannot(client):
    asha, ravi = make_token(), make_token()
    doc = (await upload(client, asha, data=PNG, name="wrong.png", title="Wrong upload")).json()
    doc_id = doc["id"]
    assert list(Path(get_settings().storage_dir).rglob(doc_id))

    assert (await client.delete(f"/api/v1/documents/{doc_id}", headers=auth(ravi))).status_code == 404
    assert (await client.delete(f"/api/v1/documents/{doc_id}", headers=auth(make_token(role="doctor")))).status_code == 404

    deleted = await client.delete(f"/api/v1/documents/{doc_id}", headers=auth(asha))
    assert deleted.status_code == 204
    assert not list(Path(get_settings().storage_dir).rglob(doc_id))
    assert (await client.get(f"/api/v1/documents/{doc_id}", headers=auth(asha))).status_code == 404
    mine = (await client.get("/api/v1/documents", headers=auth(asha))).json()
    assert all(d["id"] != doc_id for d in mine)
