"""Strict medical document verification on upload: accepts only medical prescriptions or lab reports."""

from __future__ import annotations

import base64
import json
import re
from dataclasses import dataclass
from typing import Any

import httpx
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.core.gateway import GatewayBlockedError, TransportFn, invoke_model

PROMPT = (
    "You are a strict medical prescription gatekeeper. "
    "Examine the uploaded image or PDF and decide ONLY whether it is a genuine medical prescription "
    "(a doctor's Rx / clinical prescription sheet with prescribed medicines, dosage/regimen, or doctor/clinic signature).\n"
    "Reject EVERY other file or image: lab reports, blood test tables, web screenshots, search results, "
    "random photos, selfies, receipts, invoices, ID cards, blank images, or non-prescription documents.\n"
    'Respond strictly in JSON: {"is_prescription": true|false, "document_type": "prescription"|"other", "reason": "short one-sentence reason"}'
)


@dataclass(frozen=True)
class DocumentClassification:
    is_medical_document: bool
    document_type: str  # "prescription" | "other"
    reason: str


def _parse_json_candidate(text: str) -> dict[str, Any]:
    cleaned = text.strip()
    m = re.search(r"\{.*\}", cleaned, re.DOTALL)
    if m:
        cleaned = m.group(0)
    data = json.loads(cleaned)
    if not isinstance(data, dict):
        raise ValueError("Classifier response was not a JSON object")
    return data


def _default_gemini_transport(settings: Settings) -> TransportFn | None:
    api_key = settings.gemini_api_key or settings.ai_api_key
    if not api_key:
        return None

    models = [settings.gemini_classifier_model, "gemini-3.1-flash-lite-preview", "gemini-flash-latest"]
    # Preserve order while deduplicating
    candidates = list(dict.fromkeys(m for m in models if m))

    async def call_gemini(payload: dict[str, Any]) -> dict[str, Any]:
        body = {
            "contents": [
                {
                    "role": "user",
                    "parts": [
                        {"text": PROMPT},
                        {
                            "inline_data": {
                                "mime_type": payload["content_type"],
                                "data": payload["content_b64"],
                            }
                        },
                    ],
                }
            ],
            "generationConfig": {
                "temperature": 0,
                "responseMimeType": "application/json",
            },
        }
        last_err: Exception | None = None
        async with httpx.AsyncClient(timeout=25.0) as client:
            for model in candidates:
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
                resp = await client.post(url, json=body)
                if resp.status_code in (404, 429, 503):
                    last_err = httpx.HTTPStatusError(f"Gemini returned {resp.status_code}", request=resp.request, response=resp)
                    continue
                resp.raise_for_status()
                raw = resp.json()
                text_parts = [
                    p.get("text", "")
                    for c in raw.get("candidates", [])
                    for p in c.get("content", {}).get("parts", [])
                    if isinstance(p, dict)
                ]
                parsed = _parse_json_candidate("\n".join(text_parts))
                usage = raw.get("usageMetadata") or {}
                parsed["tokens_in"] = int(usage.get("promptTokenCount", 0) or 0)
                parsed["tokens_out"] = int(usage.get("candidatesTokenCount", 0) or 0)
                return parsed
        raise last_err or RuntimeError("No Gemini classifier model responded cleanly")

    return call_gemini


async def verify_medical_document(
    db: AsyncSession,
    *,
    data: bytes,
    content_type: str,
    transport: TransportFn | None = None,
    settings: Settings | None = None,
) -> DocumentClassification | None:
    """When `document_classifier_enabled` is true, require file to be a medical prescription or lab report."""
    cfg = settings or get_settings()
    if not cfg.document_classifier_enabled:
        return None

    fn = transport or _default_gemini_transport(cfg)
    if fn is None:
        raise HTTPException(503, "Medical document verification is enabled, but GEMINI_API_KEY is missing.")

    payload = {
        "content_type": content_type,
        "byte_length": len(data),
        "content_b64": base64.b64encode(data).decode("ascii"),
    }
    try:
        res = await invoke_model(
            db,
            purpose="document_classify",
            prompt_version="doc-classify-v1",
            payload=payload,
            data_class="phi",
            transport=fn,
            settings=cfg,
        )
    except GatewayBlockedError:
        await db.commit()
        raise HTTPException(503, "Document verification gateway is not cleared for PHI routing.") from None
    except HTTPException:
        raise
    except Exception:
        await db.commit()
        raise HTTPException(
            503,
            "Could not verify whether this file is a medical prescription right now. Please try again.",
        ) from None

    out = res.output
    doc_type = str(out.get("document_type") or "other").strip().lower()
    is_rx = bool(out.get("is_prescription")) and doc_type == "prescription"
    reason = str(out.get("reason") or "").strip()

    if not is_rx:
        await db.commit()
        detail = f"Only medical prescriptions are accepted. {reason}".strip()
        raise HTTPException(422, detail)

    return DocumentClassification(is_medical_document=True, document_type="prescription", reason=reason)
