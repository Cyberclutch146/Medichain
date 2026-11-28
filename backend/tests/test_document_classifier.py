"""Medical document classifier tests: accepts lab reports, prescriptions, and medicine receipts; rejects other images/docs."""

import pytest
from sqlalchemy import func, select

from app.core.config import get_settings
from app.db.models import Document, ModelRun
from app.db.session import SessionLocal
from app.modules import classifier

from .test_documents import PNG, upload

pytestmark = pytest.mark.anyio


@pytest.mark.parametrize(
    ("doc_type", "is_medical", "reason"),
    [
        ("other", False, "This image shows a browser screenshot, not a medical document."),
        ("other", False, "This is a grocery store receipt rather than a medicine receipt."),
        ("invoice", True, "Unrecognized document type should still be rejected."),
    ],
)
async def test_rejects_non_medical_file_before_storing(client, monkeypatch, doc_type, is_medical, reason):
    asha = __import__("tests.conftest", fromlist=["make_token"]).make_token()
    monkeypatch.setenv("DOCUMENT_CLASSIFIER_ENABLED", "true")
    monkeypatch.setenv("PHI_APPROVED_PROVIDERS", '["gemini_api"]')
    get_settings.cache_clear()

    async def fake_reject(_payload: dict) -> dict:
        return {
            "is_medical_document": is_medical,
            "document_type": doc_type,
            "reason": reason,
            "tokens_in": 80,
            "tokens_out": 20,
        }

    monkeypatch.setattr(classifier, "_default_gemini_transport", lambda _s: fake_reject)
    try:
        res = await upload(client, asha, data=PNG, name="non_medical.png", title="Non medical")
        assert res.status_code == 422, res.text
        msg = res.json()["error"]["message"]
        assert "only lab reports, medical prescriptions, and medicine receipts are accepted" in msg.lower()

        async with SessionLocal() as db:
            doc_count = await db.scalar(select(func.count()).select_from(Document))
            assert doc_count == 0
            runs = (await db.scalars(select(ModelRun).where(ModelRun.purpose == "document_classify"))).all()
            assert len(runs) >= 1 and runs[-1].status == "succeeded"
    finally:
        for k in ("DOCUMENT_CLASSIFIER_ENABLED", "PHI_APPROVED_PROVIDERS"):
            monkeypatch.delenv(k, raising=False)
        get_settings.cache_clear()


@pytest.mark.parametrize(
    ("doc_type", "filename", "title", "reason"),
    [
        ("lab_report", "kft_report.png", "KFT Report", "Laboratory Kidney Function Test report."),
        ("prescription", "rx.png", "Doctor Rx", "Signed doctor Rx with prescribed medications and dosage instructions."),
        ("medicine_receipt", "pharmacy_bill.png", "Pharmacy Bill", "Chemist cash memo listing dispensed medicines."),
    ],
)
async def test_accepts_valid_medical_documents_and_sets_category(client, monkeypatch, doc_type, filename, title, reason):
    asha = __import__("tests.conftest", fromlist=["make_token"]).make_token()
    monkeypatch.setenv("DOCUMENT_CLASSIFIER_ENABLED", "true")
    monkeypatch.setenv("PHI_APPROVED_PROVIDERS", '["gemini_api"]')
    get_settings.cache_clear()

    async def accept_doc(_payload: dict) -> dict:
        return {
            "is_medical_document": True,
            "document_type": doc_type,
            "reason": reason,
            "tokens_in": 90,
            "tokens_out": 18,
        }

    monkeypatch.setattr(classifier, "_default_gemini_transport", lambda _s: accept_doc)
    try:
        res = await upload(client, asha, data=PNG, name=filename, title=title)
        assert res.status_code == 201, res.text
        assert res.json()["category"] == doc_type
    finally:
        for k in ("DOCUMENT_CLASSIFIER_ENABLED", "PHI_APPROVED_PROVIDERS"):
            monkeypatch.delenv(k, raising=False)
        get_settings.cache_clear()


async def test_unapproved_classifier_is_skipped_and_the_upload_kept(client, monkeypatch):
    """With the classifier on but Gemini not approved for patient files, the file never leaves
    and the upload still works (AI rule R10), instead of every upload failing with 503."""
    asha = __import__("tests.conftest", fromlist=["make_token"]).make_token()
    monkeypatch.setenv("DOCUMENT_CLASSIFIER_ENABLED", "true")
    get_settings.cache_clear()
    called = False

    async def must_not_run(_payload: dict) -> dict:
        nonlocal called
        called = True
        return {}

    monkeypatch.setattr(classifier, "_default_gemini_transport", lambda _s: must_not_run)
    try:
        res = await upload(client, asha, data=PNG, name="scan.png", title="Scan")
        assert res.status_code == 201, res.text
        assert not called
    finally:
        monkeypatch.delenv("DOCUMENT_CLASSIFIER_ENABLED", raising=False)
        get_settings.cache_clear()
