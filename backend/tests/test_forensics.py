"""TS-1 PDF structural forensics & 3-state trust ladder tests (B3)."""

import pytest

from app.modules import forensics

from .conftest import auth, make_token
from .test_chain import confirm, evm  # noqa: F401
from .test_documents import PDF, upload

pytestmark = pytest.mark.anyio


def make_incremental_edited_pdf() -> bytes:
    """Synthetic PDF with multiple %%EOF markers, consumer editor producer, and FreeText overlay."""
    return (
        b"%PDF-1.4\n"
        b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n"
        b"2 0 obj << /Producer (iLovePDF) /CreationDate (D:20260904100000Z) /ModDate (D:20260905140000Z) >> endobj\n"
        b"3 0 obj << /Type /Annot /Subtype /FreeText >> endobj\n"
        b"%%EOF\n"
        b"4 0 obj << /Type /Page >> endobj\n"
        b"%%EOF\n"
    )


def test_forensics_returns_non_verdict_signals_with_evidence():
    clean = forensics.analyze_pdf(PDF)
    assert clean == []

    edited = forensics.analyze_pdf(make_incremental_edited_pdf())
    codes = {s["code"] for s in edited}
    assert "multiple_eof_markers" in codes
    assert "editing_software_metadata" in codes
    assert "mod_after_creation" in codes
    assert "annotation_overlay" in codes
    for sig in edited:
        assert sig["label"]
        assert isinstance(sig["evidence"], dict) and len(sig["evidence"]) > 0


async def test_trust_ladder_states_on_upload_confirm_and_forensics(client, evm):
    asha = make_token()
    clean_doc = (await upload(client, asha, data=PDF, title="Clean PDF")).json()
    assert clean_doc["trust_state"] == "pending"
    assert clean_doc["forensic_signals"] == []

    edited_pdf = make_incremental_edited_pdf()
    edited_doc = (await upload(client, asha, data=edited_pdf, title="Edited PDF")).json()
    assert edited_doc["trust_state"] == "signs_of_editing"
    assert len(edited_doc["forensic_signals"]) >= 2

    f_res = await client.get(f"/api/v1/documents/{edited_doc['id']}/forensics", headers=auth(asha))
    assert f_res.status_code == 200
    assert f_res.json()["trust_state"] == "signs_of_editing"
    assert "not a verdict" in f_res.json()["disclaimer"].lower()

    # Confirming the clean unsigned upload moves it to "unchanged_since_upload".
    await confirm(client, asha, clean_doc["id"])
    clean_after = (await client.get(f"/api/v1/documents/{clean_doc['id']}", headers=auth(asha))).json()
    assert clean_after["trust_state"] == "unchanged_since_upload"
