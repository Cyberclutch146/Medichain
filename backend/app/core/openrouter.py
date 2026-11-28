"""OpenRouter Chat Completions client (https://openrouter.ai/docs/quickstart).

Reads `OPENROUTER_API_KEY` and `OPENROUTER_MODEL` from Settings/environment.
Never logs API keys, prompts, or PHI payloads.
"""

from __future__ import annotations

import os
from typing import Any

import httpx

from app.core.config import Settings, get_settings


class OpenRouterError(RuntimeError):
    """Raised when OpenRouter configuration is missing or the API call fails."""

    def __init__(self, message: str, *, status_code: int = 502) -> None:
        super().__init__(message)
        self.status_code = status_code


def resolve_api_key(cfg: Settings) -> str:
    """Return the configured OpenRouter API key or raise a clear configuration error."""
    key = (cfg.openrouter_api_key or os.getenv("OPENROUTER_API_KEY") or "").strip()
    if not key:
        raise OpenRouterError(
            "OPENROUTER_API_KEY is not set. Create an API key at https://openrouter.ai/keys.",
            status_code=503,
        )
    return key


async def chat_completion(
    messages: list[dict[str, Any]],
    *,
    model: str | None = None,
    temperature: float = 0.2,
    settings: Settings | None = None,
) -> dict[str, Any]:
    """Send a chat completion request to OpenRouter and return normalized text and usage."""
    cfg = settings or get_settings()
    api_key = resolve_api_key(cfg)
    base_url = (cfg.openrouter_base_url or "https://openrouter.ai/api/v1").rstrip("/")
    url = f"{base_url}/chat/completions"
    chosen_model = (model or cfg.openrouter_model or "nvidia/nemotron-3.5-lightning:free").strip()

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
        "HTTP-Referer": "http://localhost:3000",
        "X-Title": "MediChain AI",
    }
    body = {
        "model": chosen_model,
        "messages": messages,
        "temperature": temperature,
    }

    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(url, json=body, headers=headers)
    except httpx.TimeoutException as exc:
        raise OpenRouterError("OpenRouter request timed out. Please try again.", status_code=504) from exc
    except httpx.RequestError as exc:
        raise OpenRouterError("Could not reach OpenRouter right now. Please try again.", status_code=502) from exc

    if resp.status_code == 401:
        raise OpenRouterError("OpenRouter API key was rejected (401). Check OPENROUTER_API_KEY.", status_code=502)
    if resp.status_code == 402:
        raise OpenRouterError(
            "OpenRouter account has insufficient credits (402). Add credits at https://openrouter.ai/settings/credits or pick a free model in OPENROUTER_MODEL.",
            status_code=402,
        )
    if resp.status_code == 429:
        raise OpenRouterError("OpenRouter rate limit reached (429). Please retry shortly.", status_code=503)
    if resp.status_code >= 400:
        raise OpenRouterError(f"OpenRouter returned an error ({resp.status_code}).", status_code=502)

    try:
        raw = resp.json()
        content = raw["choices"][0]["message"]["content"]
    except (ValueError, KeyError, IndexError, TypeError) as exc:
        raise OpenRouterError("Unexpected response format from OpenRouter.", status_code=502) from exc

    if not isinstance(content, str) or not content.strip():
        raise OpenRouterError("OpenRouter returned an empty response.", status_code=502)

    usage = raw.get("usage") or {}
    return {
        "text": content.strip(),
        "model": str(raw.get("model") or chosen_model),
        "tokens_in": int(usage.get("prompt_tokens", 0) or 0),
        "tokens_out": int(usage.get("completion_tokens", 0) or 0),
    }
