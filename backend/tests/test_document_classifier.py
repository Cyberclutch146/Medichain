"""Medical prescription classifier tests: accepts prescriptions only, rejects all other images/docs."""

import pytest
from sqlalchemy import func, select

from app.core.config import get_settings
from app.db.models import Document, ModelRun
from app.db.session import SessionLocal
from app.modules import classifier

from .test_documents import PNG, upload

pytestmark = pytest.mark.anyio


@pytest.mark.parametrize(
    ("doc_type", "is_rx", "reason"),
    [
        ("other", False, "This image shows a browser screenshot, not a prescription."),
        ("lab_report", False, "This appears to be a lab test report rather than a prescription."),
    ],
)
async def test_rejects_any_non_prescription_file_before_storing(client, monkeypatch, doc_type, is_rx, reason):
    asha = __import__("tests.conftest", fromlist=["make_token"]).make_token()
    monkeypatch.setenv("DOCUMENT_CLASSIFIER_ENABLED", "true")
    monkeypatch.setenv("AI_GATEWAY_PROVIDER", "vertex_gemini")
    monkeypatch.setenv("AI_PROVIDER_TIER", "baa_enterprise")
    get_settings.cache_clear()

    async def fake_reject(_payload: dict) -> dict:
        return {
            "is_prescription": is_rx,
            "document_type": doc_type,
            "reason": reason,
            "tokens_in": 80,
            "tokens_out": 20,
        }

    monkeypatch.setattr(classifier, "_default_gemini_transport", lambda _s: fake_reject)
    try:
        res = await upload(client, asha, data=PNG, name="non_rx.png", title="Non prescription")
        assert res.status_code == 422, res.text
        msg = res.json()["error"]["message"]
        assert "only medical prescriptions are accepted" in msg.lower()

        async with SessionLocal() as db:
            doc_count = await db.scalar(select(func.count()).select_from(Document))
            assert doc_count == 0
            runs = (await db.scalars(select(ModelRun).where(ModelRun.purpose == "document_classify"))).all()
            assert len(runs) >= 1 and runs[-1].status == "succeeded"
    finally:
        for k in ("DOCUMENT_CLASSIFIER_ENABLED", "AI_GATEWAY_PROVIDER", "AI_PROVIDER_TIER"):
            monkeypatch.delenv(k, raising=False)
        get_settings.cache_clear()


async def test_accepts_valid_prescription_and_sets_category(client, monkeypatch):
    asha = __import__("tests.conftest", fromlist=["make_token"]).make_token()
    monkeypatch.setenv("DOCUMENT_CLASSIFIER_ENABLED", "true")
    monkeypatch.setenv("AI_GATEWAY_PROVIDER", "vertex_gemini")
    monkeypatch.setenv("AI_PROVIDER_TIER", "baa_enterprise")
    get_settings.cache_clear()

    async def accept_rx(_payload: dict) -> dict:
        return {
            "is_prescription": True,
            "document_type": "prescription",
            "reason": "Signed doctor Rx with prescribed medications and dosage instructions.",
            "tokens_in": 90,
            "tokens_out": 18,
        }

    monkeypatch.setattr(classifier, "_default_gemini_transport", lambda _s: accept_rx)
    try:
        res = await upload(client, asha, data=PNG, name="rx.png", title="Doctor Rx")
        assert res.status_code == 201, res.text
        assert res.json()["category"] == "prescription"
    finally:
        for k in ("DOCUMENT_CLASSIFIER_ENABLED", "AI_GATEWAY_PROVIDER", "AI_PROVIDER_TIER"):
            monkeypatch.delenv(k, raising=False)
        get_settings.cache_clear()
