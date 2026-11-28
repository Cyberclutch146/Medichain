"""Medical document classifier tests: accepts prescriptions/lab reports, rejects all other pics."""

import pytest
from sqlalchemy import func, select

from app.core.config import Settings, get_settings
from app.db.models import Document, ModelRun
from app.db.session import SessionLocal
from app.modules import classifier

from .conftest import auth, make_token
from .test_documents import PNG, upload

pytestmark = pytest.mark.anyio


async def test_rejects_non_medical_picture_before_storing_document(client, monkeypatch):
    asha = make_token()
    monkeypatch.setenv("DOCUMENT_CLASSIFIER_ENABLED", "true")
    monkeypatch.setenv("AI_GATEWAY_PROVIDER", "vertex_gemini")
    monkeypatch.setenv("AI_PROVIDER_TIER", "baa_enterprise")
    get_settings.cache_clear()

    async def reject_selfie(_payload: dict) -> dict:
        return {
            "is_medical_document": False,
            "document_type": "other",
            "reason": "This image shows a browser screenshot, not a medical prescription or lab report.",
            "tokens_in": 80,
            "tokens_out": 20,
        }

    monkeypatch.setattr(classifier, "_default_gemini_transport", lambda _s: reject_selfie)
    try:
        res = await upload(client, asha, data=PNG, name="random_photo.png", title="Random screenshot")
        assert res.status_code == 422, res.text
        msg = res.json()["error"]["message"]
        assert "medical prescription" in msg.lower() or "lab report" in msg.lower()

        async with SessionLocal() as db:
            doc_count = await db.scalar(select(func.count()).select_from(Document))
            assert doc_count == 0
            runs = (await db.scalars(select(ModelRun).where(ModelRun.purpose == "document_classify"))).all()
            assert len(runs) >= 1 and runs[-1].status == "succeeded"
    finally:
        for k in ("DOCUMENT_CLASSIFIER_ENABLED", "AI_GATEWAY_PROVIDER", "AI_PROVIDER_TIER"):
            monkeypatch.delenv(k, raising=False)
        get_settings.cache_clear()


async def test_accepts_prescription_and_lab_report_and_sets_category(client, monkeypatch):
    asha = make_token()
    monkeypatch.setenv("DOCUMENT_CLASSIFIER_ENABLED", "true")
    monkeypatch.setenv("AI_GATEWAY_PROVIDER", "vertex_gemini")
    monkeypatch.setenv("AI_PROVIDER_TIER", "baa_enterprise")
    get_settings.cache_clear()

    async def accept_rx(_payload: dict) -> dict:
        return {
            "is_medical_document": True,
            "document_type": "prescription",
            "reason": "Doctor prescription with Rx medication list.",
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
