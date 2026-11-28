"""Account rights tests (F5, F6): data export (GET /me/export) and crypto-shredding (DELETE /me)."""

import io
import json
import logging
import zipfile

import pytest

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
