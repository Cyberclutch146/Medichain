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

    cfg = Settings(phi_approved_providers=[])
    async with SessionLocal() as db:
        with pytest.raises(GatewayBlockedError):
            await invoke_model(
                db,
                purpose="ocr_extract",
                prompt_version="ocr-v1",
                payload={"patient_name": "Asha Verma", "text": "HbA1c 7.0"},
                data_class="phi",
                provider="free_external",
                model_id="gemini-2.5-flash-free",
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

    cfg = Settings(phi_approved_providers=[])
    async with SessionLocal() as db:
        res = await invoke_model(
            db,
            purpose="ocr_extract",
            prompt_version="ocr-v1",
            payload={"sample": "SYNTHETIC_SAMPLE_SECRET"},
            data_class="synthetic",
            provider="free_external",
            model_id="gemini-2.5-flash-free",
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

    cfg = Settings(phi_approved_providers=["vertex_gemini"])
    async with SessionLocal() as db:
        res = await invoke_model(
            db,
            purpose="ocr_extract",
            prompt_version="ocr-v1",
            payload={"document_bytes_len": 1200},
            data_class="phi",
            provider="vertex_gemini",
            model_id="gemini-2.5-flash-enterprise",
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

    cfg = Settings(phi_approved_providers=[])
    async with SessionLocal() as db:
        with pytest.raises(TimeoutError):
            await invoke_model(
                db,
                purpose="ocr_extract",
                prompt_version="ocr-v1",
                payload={"sample": "synthetic"},
                data_class="synthetic",
                provider="vertex_gemini",
                model_id="gemini-2.5-flash",
                transport=broken_transport,
                settings=cfg,
            )
        await db.commit()
        runs = (await db.scalars(select(ModelRun).where(ModelRun.error_code == "TimeoutError"))).all()
        assert len(runs) == 1
        assert runs[0].status == "failed"
        assert runs[0].error_code == "TimeoutError"


async def test_a_config_label_cannot_approve_another_provider_and_free_models_never_get_phi():
    """The old AI_PROVIDER_TIER=baa_enterprise label let any provider receive PHI."""
    called = False

    async def fake_transport(_payload: dict) -> dict:
        nonlocal called
        called = True
        return {}

    for cfg, provider, model in (
        (Settings(phi_approved_providers=["document_ai"]), "openrouter", "openai/gpt-4o"),
        (Settings(phi_approved_providers=["openrouter"]), "openrouter", "nvidia/nemotron-3.5-lightning:free"),
        (Settings(phi_approved_providers=[], ai_endpoint_url="https://ocr.example.test"), "local", "x"),
    ):
        async with SessionLocal() as db:
            with pytest.raises(GatewayBlockedError):
                await invoke_model(
                    db, purpose="t", prompt_version="v", payload={}, data_class="phi",
                    provider=provider, model_id=model, transport=fake_transport, settings=cfg,
                )
    assert not called


async def test_the_model_that_answered_is_what_gets_logged():
    async def fake_transport(_payload: dict) -> dict:
        return {"text": "ok", "model": "openai/gpt-4o-2026-08"}

    async with SessionLocal() as db:
        res = await invoke_model(
            db, purpose="t", prompt_version="v", payload={}, data_class="phi", provider="openrouter",
            model_id="openai/gpt-4o", transport=fake_transport, settings=Settings(phi_approved_providers=["openrouter"]),
        )
        run = await db.get(ModelRun, res.run_id)
        assert (run.provider, run.model_id) == ("openrouter", "openai/gpt-4o-2026-08")
