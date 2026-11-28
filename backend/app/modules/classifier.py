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
    "You are a strict medical document gatekeeper for a health records vault. "
    "Examine the uploaded image or PDF and determine ONLY whether it is:\n"
    "1. A legitimate diagnostic lab report / pathology / blood / urine / radiology report ('lab_report'), OR\n"
    "2. A legitimate medical prescription / doctor Rx / clinical discharge or consultation medication note ('prescription').\n"
    "Reject everything else ('other'): web browser screenshots, search result pages, random photos, selfies, scenery, "
    "memes, receipts unrelated to medical testing/prescriptions, blank images, or decorative graphics.\n"
    'Respond strictly in JSON: {"is_medical_document": true|false, "document_type": "lab_report"|"prescription"|"other", "reason": "short one-sentence reason"}'
)


@dataclass(frozen=True)
class DocumentClassification:
    is_medical_document: bool
    document_type: str  # "lab_report" | "prescription" | "other"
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
            "Could not verify whether this file is a medical prescription or lab report right now. Please try again.",
        ) from None

    out = res.output
    is_med = bool(out.get("is_medical_document"))
    doc_type = str(out.get("document_type") or "other").strip().lower()
    reason = str(out.get("reason") or "").strip()

    if not is_med or doc_type not in ("lab_report", "prescription"):
        await db.commit()
        detail = f"Only medical prescriptions or lab reports are accepted. {reason}".strip()
        raise HTTPException(422, detail)

    return DocumentClassification(is_medical_document=True, document_type=doc_type, reason=reason)
