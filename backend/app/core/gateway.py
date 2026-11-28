"""Model gateway (C1, AI rules R5, R9, R10).

Every model call passes through `invoke_model`, which:
1. Enforces `data_class` (`"synthetic"` | `"phi"`): real PHI is refused before any network
   call unless the call's real destination is in PHI_APPROVED_PROVIDERS. Free models
   (`:free`) never get PHI; `local` (no network call) always may.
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


LOCAL = "local"  # the default transport with no AI_ENDPOINT_URL: nothing leaves the process


def phi_allowed(settings: Settings, provider: str, model_id: str) -> bool:
    """PHI may go only where the operator approved that exact provider. Free model tiers may keep
    or train on their inputs, so they are refused whatever the list says."""
    if provider == LOCAL:
        return not settings.ai_endpoint_url
    if model_id.endswith(":free"):
        return False
    return provider in settings.phi_approved_providers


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
    provider: str,
    model_id: str,
    transport: TransportFn | None = None,
    settings: Settings | None = None,
) -> GatewayResult:
    """`provider` and `model_id` name where the payload really goes; they decide the PHI check
    and are what `model_runs` records."""
    cfg = settings or get_settings()
    if data_class not in ("synthetic", "phi"):
        raise ValueError(f"Unsupported data_class: {data_class}")

    run_id = uuid.uuid4()
    if data_class == "phi" and not phi_allowed(cfg, provider, model_id):
        db.add(
            ModelRun(
                id=run_id,
                purpose=purpose,
                provider=provider,
                model_id=model_id,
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
            f"PHI blocked: provider {provider} (model {model_id}) is not in PHI_APPROVED_PROVIDERS"
        )

    started = time.perf_counter()
    try:
        output = await (transport(payload) if transport else _default_transport(cfg, payload))
        latency_ms = max(0, int((time.perf_counter() - started) * 1000))
        db.add(
            ModelRun(
                id=run_id,
                purpose=purpose,
                provider=provider,
                model_id=str(output.get("model") or model_id)[:80],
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
            model_id=model_id,
            prompt_version=prompt_version,
        )
    except Exception as exc:
        latency_ms = max(0, int((time.perf_counter() - started) * 1000))
        db.add(
            ModelRun(
                id=run_id,
                purpose=purpose,
                provider=provider,
                model_id=model_id,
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
