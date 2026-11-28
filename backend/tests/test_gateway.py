"""Model gateway enforcement tests (C1): synthetic vs PHI data classification and model_runs auditability."""

import pytest
from sqlalchemy import select

from app.core.config import Settings
from app.core.gateway import GatewayBlockedError, invoke_model
from app.db.models import ModelRun
from app.db.session import SessionLocal

pytestmark = pytest.mark.anyio


async def test_blocks_phi_on_free_or_synthetic_only_tier_and_records_blocked_run():
    called = False

    async def fake_transport(_payload: dict) -> dict:
        nonlocal called
        called = True
        return {"text": "should never run", "tokens_in": 10, "tokens_out": 5}

    cfg = Settings(
        ai_gateway_provider="free_external",
        ai_provider_tier="synthetic_only",
        ai_model_id="gemini-2.5-flash-free",
    )
    async with SessionLocal() as db:
        with pytest.raises(GatewayBlockedError):
            await invoke_model(
                db,
                purpose="ocr_extract",
                prompt_version="ocr-v1",
                payload={"patient_name": "Asha Verma", "text": "HbA1c 7.0"},
                data_class="phi",
                transport=fake_transport,
                settings=cfg,
            )
        await db.commit()

        runs = (await db.scalars(select(ModelRun).where(ModelRun.error_code == "phi_not_permitted"))).all()
        assert len(runs) >= 1
        latest = runs[-1]
        assert latest.status == "blocked"
        assert latest.data_class == "phi"
        assert latest.provider == "free_external"
        assert latest.error_code == "phi_not_permitted"
        assert not called


async def test_allows_synthetic_data_and_records_metrics_without_storing_payload():
    async def fake_transport(_payload: dict) -> dict:
        return {"observations": [{"analyte_code": "hba1c", "value": 7.1}], "tokens_in": 42, "tokens_out": 18}

    cfg = Settings(
        ai_gateway_provider="free_external",
        ai_provider_tier="synthetic_only",
        ai_model_id="gemini-2.5-flash-free",
    )
    async with SessionLocal() as db:
        res = await invoke_model(
            db,
            purpose="ocr_extract",
            prompt_version="ocr-v1",
            payload={"sample": "SYNTHETIC_SAMPLE_SECRET"},
            data_class="synthetic",
            transport=fake_transport,
            settings=cfg,
        )
        await db.commit()

        assert res.output["observations"][0]["value"] == 7.1
        run = await db.get(ModelRun, res.run_id)
        assert run is not None
        assert run.status == "succeeded"
        assert run.data_class == "synthetic"
        assert run.model_id == "gemini-2.5-flash-free"
        assert run.prompt_version == "ocr-v1"
        assert run.tokens_in == 42
        assert run.tokens_out == 18
        assert run.latency_ms >= 0


async def test_allows_phi_when_enterprise_baa_tier_configured():
    async def fake_transport(_payload: dict) -> dict:
        return {"ok": True, "tokens_in": 15, "tokens_out": 4}

    cfg = Settings(
        ai_gateway_provider="vertex_gemini",
        ai_provider_tier="baa_enterprise",
        ai_model_id="gemini-2.5-flash-enterprise",
    )
    async with SessionLocal() as db:
        res = await invoke_model(
            db,
            purpose="ocr_extract",
            prompt_version="ocr-v1",
            payload={"document_bytes_len": 1200},
            data_class="phi",
            transport=fake_transport,
            settings=cfg,
        )
        await db.commit()

        run = await db.get(ModelRun, res.run_id)
        assert run is not None
        assert run.status == "succeeded"
        assert run.data_class == "phi"
        assert run.provider == "vertex_gemini"


async def test_records_failed_run_when_transport_raises():
    async def broken_transport(_payload: dict) -> dict:
        raise TimeoutError("upstream timeout")

    cfg = Settings(
        ai_gateway_provider="vertex_gemini",
        ai_provider_tier="synthetic_only",
        ai_model_id="gemini-2.5-flash",
    )
    async with SessionLocal() as db:
        with pytest.raises(TimeoutError):
            await invoke_model(
                db,
                purpose="ocr_extract",
                prompt_version="ocr-v1",
                payload={"sample": "synthetic"},
                data_class="synthetic",
                transport=broken_transport,
                settings=cfg,
            )
        await db.commit()
        runs = (await db.scalars(select(ModelRun).where(ModelRun.error_code == "TimeoutError"))).all()
        assert len(runs) == 1
        assert runs[0].status == "failed"
        assert runs[0].error_code == "TimeoutError"
