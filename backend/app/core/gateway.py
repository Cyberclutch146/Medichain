"""Model gateway (C1, AI rules R5, R9, R10).

Every model call passes through `invoke_model`, which:
1. Enforces `data_class` (`"synthetic"` | `"phi"`): real PHI is refused before any network
   call unless the configured provider tier is `"baa_enterprise"`. Free/non-BAA external
   tiers are always blocked for PHI.
2. Logs `ModelRun` metadata (model_id, prompt_version, data_class, latency_ms, token counts,
   status) without writing PHI payloads or outputs.
"""

from __future__ import annotations

import time
import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any, Literal

import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.db.models import ModelRun

DataClass = Literal["synthetic", "phi"]
TransportFn = Callable[[dict[str, Any]], Awaitable[dict[str, Any]]]


class GatewayBlockedError(RuntimeError):
    """Raised when `data_class` is not allowed on the configured provider/tier."""


@dataclass
class GatewayResult:
    run_id: uuid.UUID
    output: dict[str, Any]
    model_id: str
    prompt_version: str


def phi_allowed(settings: Settings) -> bool:
    """Only enterprise/BAA endpoints may receive real PHI; free external tiers are always blocked."""
    if settings.ai_gateway_provider == "free_external":
        return False
    return settings.ai_provider_tier == "baa_enterprise"


async def _default_transport(settings: Settings, payload: dict[str, Any]) -> dict[str, Any]:
    if not settings.ai_endpoint_url:
        return {"text": str(payload.get("text", "")), "tokens_in": 0, "tokens_out": 0}
    headers = {"Content-Type": "application/json"}
    if settings.ai_api_key:
        headers["Authorization"] = f"Bearer {settings.ai_api_key}"
    async with httpx.AsyncClient(timeout=20.0) as client:
        resp = await client.post(settings.ai_endpoint_url, json=payload, headers=headers)
        resp.raise_for_status()
        data = resp.json()
        return data if isinstance(data, dict) else {"result": data}


async def invoke_model(
    db: AsyncSession,
    *,
    purpose: str,
    prompt_version: str,
    payload: dict[str, Any],
    data_class: DataClass,
    transport: TransportFn | None = None,
    settings: Settings | None = None,
) -> GatewayResult:
    cfg = settings or get_settings()
    if data_class not in ("synthetic", "phi"):
        raise ValueError(f"Unsupported data_class: {data_class}")

    run_id = uuid.uuid4()
    if data_class == "phi" and not phi_allowed(cfg):
        db.add(
            ModelRun(
                id=run_id,
                purpose=purpose,
                provider=cfg.ai_gateway_provider,
                model_id=cfg.ai_model_id,
                prompt_version=prompt_version,
                data_class=data_class,
                status="blocked",
                latency_ms=0,
                tokens_in=0,
                tokens_out=0,
                error_code="phi_not_permitted",
            )
        )
        await db.flush()
        raise GatewayBlockedError(
            f"PHI blocked: provider={cfg.ai_gateway_provider} tier={cfg.ai_provider_tier} requires baa_enterprise"
        )

    started = time.perf_counter()
    try:
        output = await (transport(payload) if transport else _default_transport(cfg, payload))
        latency_ms = max(0, int((time.perf_counter() - started) * 1000))
        db.add(
            ModelRun(
                id=run_id,
                purpose=purpose,
                provider=cfg.ai_gateway_provider,
                model_id=cfg.ai_model_id,
                prompt_version=prompt_version,
                data_class=data_class,
                status="succeeded",
                latency_ms=latency_ms,
                tokens_in=int(output.get("tokens_in", 0) or 0),
                tokens_out=int(output.get("tokens_out", 0) or 0),
                error_code=None,
            )
        )
        await db.flush()
        return GatewayResult(
            run_id=run_id,
            output=output,
            model_id=cfg.ai_model_id,
            prompt_version=prompt_version,
        )
    except Exception as exc:
        latency_ms = max(0, int((time.perf_counter() - started) * 1000))
        db.add(
            ModelRun(
                id=run_id,
                purpose=purpose,
                provider=cfg.ai_gateway_provider,
                model_id=cfg.ai_model_id,
                prompt_version=prompt_version,
                data_class=data_class,
                status="failed",
                latency_ms=latency_ms,
                tokens_in=0,
                tokens_out=0,
                error_code=type(exc).__name__[:64],
            )
        )
        await db.flush()
        raise
