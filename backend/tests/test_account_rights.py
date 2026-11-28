"""Account rights tests (F5, F6): data export (GET /me/export) and crypto-shredding (DELETE /me)."""

import io
import json
import logging
import uuid
import zipfile
from pathlib import Path

import pytest
from cryptography.exceptions import InvalidTag

from app.core import crypto
from app.core.config import get_settings
from app.db.models import Document, User, UserKey
from app.db.session import SessionLocal
from app.modules import audit

from .conftest import auth, make_token
from .test_analytics import SEPT, report
from .test_documents import PDF, upload

pytestmark = pytest.mark.anyio


async def test_export_returns_zip_with_decrypted_files_and_confirmed_observations(client, caplog):
    caplog.set_level(logging.DEBUG)
    asha = make_token(email="asha.export@example.com")
    confirmed_id = await report(client, asha, SEPT, "2026-09-04", confirm=True)
    unconfirmed_id = await report(client, asha, PDF, "2026-10-01", confirm=False)

    r = await client.get("/api/v1/me/export", headers=auth(asha))
    assert r.status_code == 200
    assert r.headers["content-type"] == "application/zip"
    assert r.headers["cache-control"] == "no-store"

    with zipfile.ZipFile(io.BytesIO(r.content)) as zf:
        names = set(zf.namelist())
        assert "manifest.json" in names
        assert "observations.json" in names

        manifest = json.loads(zf.read("manifest.json"))
        doc_entries = {d["id"]: d for d in manifest["documents"]}
        assert set(doc_entries) == {confirmed_id, unconfirmed_id}
        assert zf.read(doc_entries[confirmed_id]["file_path"]) == SEPT
        assert zf.read(doc_entries[unconfirmed_id]["file_path"]) == PDF

        obs = json.loads(zf.read("observations.json"))
        assert len(obs) > 0
        assert all(o["document_id"] == confirmed_id for o in obs)  # only confirmed observations (AI rule R3)

    # Export is logged in the patient's audit chain.
    log = (await client.get("/api/v1/access-log", headers=auth(asha))).json()
    assert log["chain_intact"] is True
    assert log["events"][0]["action"] == "export"

    # No PHI leaks into logs.
    for secret in ("asha.export@example.com", "Glycemic panel, synthetic"):
        assert secret not in caplog.text


async def test_export_is_patient_only_and_never_includes_other_patients(client):
    asha, ravi, doc = make_token(), make_token(), make_token(role="doctor")
    asha_doc = (await upload(client, asha, title="Asha Secret")).json()["id"]
    await upload(client, ravi, title="Ravi Report")

    assert (await client.get("/api/v1/me/export", headers=auth(doc))).status_code == 403

    r = await client.get("/api/v1/me/export", headers=auth(ravi))
    assert r.status_code == 200
    with zipfile.ZipFile(io.BytesIO(r.content)) as zf:
        manifest = json.loads(zf.read("manifest.json"))
        assert all(d["id"] != asha_doc for d in manifest["documents"])


async def test_per_patient_kek_split_isolates_patient_keys(client):
    asha_id, ravi_id = str(uuid.uuid4()), str(uuid.uuid4())
    asha, ravi = make_token(asha_id), make_token(ravi_id)
    doc_a = (await upload(client, asha)).json()["id"]
    doc_b = (await upload(client, ravi)).json()["id"]

    async with SessionLocal() as db:
        key_a = await db.get(UserKey, uuid.UUID(asha_id))
        key_b = await db.get(UserKey, uuid.UUID(ravi_id))
        row_a = await db.get(Document, uuid.UUID(doc_a))
        row_b = await db.get(Document, uuid.UUID(doc_b))
        assert key_a is not None and key_b is not None
        assert key_a.kek_enc != key_b.kek_enc

        kek_a = crypto.unwrap_key(crypto.master_kek(), key_a.kek_enc)
        kek_b = crypto.unwrap_key(crypto.master_kek(), key_b.kek_enc)
        assert kek_a != kek_b
        # MASTER_KEK cannot unwrap a document DEK directly; only the patient's KEK can.
        with pytest.raises(InvalidTag):
            crypto.unwrap_key(crypto.master_kek(), row_a.enc_dek)
        with pytest.raises(InvalidTag):
            crypto.unwrap_key(kek_b, row_a.enc_dek)
        dek_a = crypto.unwrap_key(kek_a, row_a.enc_dek)
        assert len(dek_a) == 32
        assert crypto.unwrap_key(kek_b, row_b.enc_dek) != dek_a


async def test_delete_me_crypto_shreds_account_and_preserves_id_only_audit_chain(client):
    asha_id = str(uuid.uuid4())
    asha = make_token(asha_id, email="asha.shred@example.com", phone="+919000000001")
    await client.patch("/api/v1/me", headers=auth(asha), json={"full_name": "Asha Sharma"})
    doc_id = await report(client, asha, SEPT, "2026-09-04", confirm=True)

    r = await client.delete("/api/v1/me", headers=auth(asha))
    assert r.status_code == 204

    # Subsequent calls with the old token are rejected.
    assert (await client.get("/api/v1/me", headers=auth(asha))).status_code == 401
    assert (await client.get(f"/api/v1/documents/{doc_id}", headers=auth(asha))).status_code == 401

    async with SessionLocal() as db:
        # Per-patient key material is destroyed and PII is wiped.
        assert await db.get(UserKey, uuid.UUID(asha_id)) is None
        u = await db.get(User, uuid.UUID(asha_id))
        assert u is not None and u.deleted_at is not None
        assert u.email is None and u.full_name is None and u.phone is None and u.has_login is False
        assert await db.get(Document, uuid.UUID(doc_id)) is None

        # ID-only audit rows are preserved and hash chain stays intact.
        events = await audit.events_for_patient(db, uuid.UUID(asha_id))
        assert len(events) >= 2
        assert events[-1].action == "account_delete"
        assert audit.chain_is_intact(events) is True

    # Storage ciphertext blob is removed.
    assert list(Path(get_settings().storage_dir).rglob(doc_id)) == []


async def test_delete_me_leaves_no_email_or_report_title_behind(client):
    from sqlalchemy import select

    from app.db.models import AccessNotification, DoctorInstruction

    from .test_consents import grant, sign_in

    asha_id = str(uuid.uuid4())
    asha = make_token(asha_id, email="asha.gone@example.com")
    rao = make_token(role="doctor")
    await sign_in(client, asha)
    rao_id = await sign_in(client, rao)
    doc_id = await report(client, asha, SEPT, "2026-09-04")
    await grant(client, asha, rao_id)
    assert (await client.get(f"/api/v1/documents/{doc_id}", headers=auth(rao))).status_code == 200
    async with SessionLocal() as db:
        assert (await db.scalars(select(AccessNotification).where(AccessNotification.patient_id == uuid.UUID(asha_id)))).all()

    note = await client.post(f"/api/v1/doctor/patients/{asha_id}/instructions", headers=auth(rao), data={"message": "Repeat HbA1c in 3 months."})
    assert note.status_code == 201, note.text

    assert (await client.delete("/api/v1/me", headers=auth(asha))).status_code == 204
    async with SessionLocal() as db:
        left = (await db.scalars(select(AccessNotification).where(AccessNotification.patient_id == uuid.UUID(asha_id)))).all()
        assert left == []
        assert (await db.scalars(select(DoctorInstruction).where(DoctorInstruction.patient_id == uuid.UUID(asha_id)))).all() == []


async def test_a_guardian_cannot_strand_a_dependant_by_deleting_their_account(client):
    guardian = make_token()
    await client.post("/api/v1/auth/session/exchange", headers=auth(guardian))
    dep = await client.post("/api/v1/care/dependants", headers=auth(guardian), json={"full_name": "Aarav Sharma"})
    assert dep.status_code == 201

    r = await client.delete("/api/v1/me", headers=auth(guardian))
    assert r.status_code == 409
    assert (await client.get("/api/v1/me", headers=auth(guardian))).status_code == 200  # nothing was deleted


async def test_master_key_rotation_keeps_every_file_readable(client):
    import os

    import pytest as _pytest
    from cryptography.exceptions import InvalidTag

    from app.core.config import get_settings

    asha = make_token()
    doc_id = await report(client, asha, SEPT, "2026-09-04")
    old, new = crypto.master_kek(), os.urandom(32)

    async with SessionLocal() as db:
        with _pytest.raises(InvalidTag):  # a wrong current key changes nothing
            await crypto.rewrap_patient_keys(db, os.urandom(32), new)
        assert await crypto.rewrap_patient_keys(db, old, new) >= 1
        await db.commit()

    settings = get_settings()
    previous = settings.master_kek
    settings.master_kek = __import__("base64").b64encode(new).decode()
    try:
        r = await client.get(f"/api/v1/documents/{doc_id}/file", headers=auth(asha))
        assert r.status_code == 200 and r.content == SEPT
    finally:
        settings.master_kek = previous
