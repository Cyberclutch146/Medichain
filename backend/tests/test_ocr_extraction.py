"""OCR scan & photo extraction tests (C2, AI rules R3, R5, R9, R10)."""

import uuid

import pytest
from sqlalchemy import select

from app.core.config import Settings
from app.db.models import Document, ModelRun, Observation, User
from app.db.session import SessionLocal
from app.modules.ocr import extract_scan_observations

from .conftest import auth, make_token
from .test_documents import PNG, upload

pytestmark = pytest.mark.anyio


async def test_ocr_routes_through_gateway_flags_low_confidence_and_records_model_run(client):
    asha = make_token()
    await client.post("/api/v1/auth/session/exchange", headers=auth(asha))
    doc_json = (await upload(client, asha, data=PNG, name="phone_photo.png")).json()
    doc_id = uuid.UUID(doc_json["id"])

    async def fake_ocr_transport(_payload: dict) -> dict:
        return {
            "observations": [
                {
                    "analyte_code": "hba1c",
                    "value": 7.4,
                    "value_text": "7.4",
                    "unit": "%",
                    "ref_text": "< 7.0",
                    "confidence": 0.72,  # below threshold -> must flag for review
                    "page": 1,
                    "bbox": [40.0, 120.0, 220.0, 138.0],
                },
                {
                    "analyte_code": "creatinine",
                    "value": 0.9,
                    "value_text": "0.9",
                    "unit": "mg/dL",
                    "ref_text": "0.6 - 1.2",
                    "confidence": 0.94,
                    "page": 1,
                    "bbox": [40.0, 160.0, 220.0, 178.0],
                },
            ],
            "tokens_in": 120,
            "tokens_out": 45,
        }

    cfg = Settings(ai_gateway_provider="document_ai", phi_approved_providers=["document_ai"], ai_model_id="docai-ocr-v1")
    async with SessionLocal() as db:
        doc = await db.get(Document, doc_id)
        obs = await extract_scan_observations(
            db,
            doc,
            PNG,
            data_class="phi",
            transport=fake_ocr_transport,
            settings=cfg,
        )
        db.add_all(obs)
        await db.commit()

    ext = (await client.get(f"/api/v1/documents/{doc_id}/extraction", headers=auth(asha))).json()
    assert ext["extraction_status"] == "proposed"
    assert len(ext["observations"]) == 2
    by_code = {o["analyte_code"]: o for o in ext["observations"]}
    assert by_code["hba1c"]["method"] == "ocr_model"
    assert by_code["hba1c"]["needs_review"] is True
    assert "confirm" in (by_code["hba1c"]["review_reason"] or "").lower()
    assert by_code["hba1c"]["model_run_id"] is not None
    assert by_code["creatinine"]["needs_review"] is False
    assert by_code["creatinine"]["model_run_id"] == by_code["hba1c"]["model_run_id"]

    async with SessionLocal() as db:
        run = await db.get(ModelRun, uuid.UUID(by_code["hba1c"]["model_run_id"]))
        assert run is not None and run.purpose == "ocr_extract" and run.status == "succeeded"


async def test_ocr_blocks_phi_on_free_tier_and_falls_back_to_manual_R10(client):
    asha = make_token()
    await client.post("/api/v1/auth/session/exchange", headers=auth(asha))
    doc_json = (await upload(client, asha, data=PNG, name="scan.png")).json()
    doc_id = uuid.UUID(doc_json["id"])

    called = False

    async def should_not_be_called(_payload: dict) -> dict:
        nonlocal called
        called = True
        return {}

    cfg = Settings(ai_gateway_provider="free_external", phi_approved_providers=[], ai_model_id="free-ocr")
    async with SessionLocal() as db:
        doc = await db.get(Document, doc_id)
        obs = await extract_scan_observations(
            db,
            doc,
            PNG,
            data_class="phi",
            transport=should_not_be_called,
            settings=cfg,
        )
        await db.commit()

    assert obs == []
    assert not called
    ext = (await client.get(f"/api/v1/documents/{doc_id}/extraction", headers=auth(asha))).json()
    assert ext["extraction_status"] == "manual"
    assert ext["observations"] == []


async def test_ocr_endpoint_treats_the_file_as_phi_whatever_the_caller_says(client):
    asha = make_token()
    await client.post("/api/v1/auth/session/exchange", headers=auth(asha))
    doc_json = (await upload(client, asha, data=PNG, name="synthetic_scan.png")).json()
    doc_id = doc_json["id"]

    res = await client.post(
        f"/api/v1/documents/{doc_id}/ocr",
        headers=auth(asha),
        json={"data_class": "synthetic", "ocr_text": "HbA1c 6.8 % < 7.0"},  # data_class is ignored
    )
    assert res.status_code == 200, res.text
    async with SessionLocal() as db:
        run = (await db.scalars(select(ModelRun).where(ModelRun.purpose == "ocr_extract"))).all()[-1]
        assert (run.data_class, run.provider) == ("phi", "local")  # local: nothing left the server
    body = res.json()
    assert body["extraction_status"] == "proposed"
    assert len(body["observations"]) == 1
    assert body["observations"][0]["analyte_code"] == "hba1c"
    assert body["observations"][0]["value_num"] == 6.8
    assert body["observations"][0]["needs_review"] is True  # OCR reads prompt confirmation before analytics
    assert body["observations"][0]["model_run_id"] is not None
