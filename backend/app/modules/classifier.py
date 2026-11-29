"""Strict medical document verification on upload: accepts lab reports, prescriptions, or medicine receipts."""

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

ALLOWED_DOCUMENT_TYPES = frozenset({"lab_report", "prescription", "medicine_receipt"})

PROMPT = (
    "You are a strict medical document gatekeeper. "
    "Examine the uploaded image or PDF and classify it into ONE of these accepted medical categories:\n"
    '1. "prescription": Medical prescriptions (a doctor\'s Rx / clinical prescription sheet, clinic letterhead, Rx symbol, prescribed medicines, dosage/regimen like Tab/Cap/Syp/1-0-1, or doctor signature — even if it also advises lab tests like CBC or KFT, it is still a "prescription" unless it contains actual lab test results).\n'
    '2. "lab_report": Diagnostic or laboratory test reports containing measured test results, values, units, or reference ranges (blood/urine/stool/pathology tests, KFT, LFT, CBC, HbA1c, lipid profile, radiology/imaging reports).\n'
    '3. "medicine_receipt": Pharmacy or medicine purchase receipts/bills (chemist cash memo, pharmacy invoice, or medicine bill listing dispensed medications/drugs, batch/MRP/quantity).\n'
    'Reject EVERY other file or image as "other": random photos, selfies, nature/food/object pictures, '
    "browser or app screenshots, search results, non-medical receipts/invoices (grocery, restaurant, electronics, travel), "
    "ID cards, blank images, or non-medical documents.\n"
    'Respond strictly in JSON: {"is_medical_document": true|false, "document_type": "lab_report"|"prescription"|"medicine_receipt"|"other", "reason": "short one-sentence reason"}'
)


@dataclass(frozen=True)
class DocumentClassification:
    is_medical_document: bool
    document_type: str  # "lab_report" | "prescription" | "medicine_receipt" | "other"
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
    api_key = settings.gemini_api_key  # never AI_API_KEY: that belongs to a different provider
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
                # The key goes in a header: a query string ends up in proxy and access logs.
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
                resp = await client.post(url, json=body, headers={"x-goog-api-key": api_key})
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
                parsed["model"] = model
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
    """When `document_classifier_enabled` is true, require file to be a lab report, prescription, or medicine receipt."""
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
            prompt_version="doc-classify-v2",
            payload=payload,
            data_class="phi",
            provider="gemini_api",  # the Gemini Developer API (generativelanguage.googleapis.com), not Vertex AI
            model_id=cfg.gemini_classifier_model,
            transport=fn,
            settings=cfg,
        )
    except GatewayBlockedError:
        return None  # not approved for patient files: skip the check, keep the upload (AI rule R10)
    except HTTPException:
        raise
    except Exception:
        await db.commit()
        raise HTTPException(
            503,
            "Could not verify whether this file is a valid medical document right now. Please try again.",
        ) from None

    out = res.output
    doc_type = str(out.get("document_type") or "other").strip().lower()
    raw_flag = out.get("is_medical_document")
    if raw_flag is None:
        raw_flag = out.get("is_prescription")
    is_allowed = bool(raw_flag) and doc_type in ALLOWED_DOCUMENT_TYPES
    reason = str(out.get("reason") or "").strip()

    if not is_allowed:
        await db.commit()
        detail = f"Only lab reports, medical prescriptions, and medicine receipts are accepted. {reason}".strip()
        raise HTTPException(422, detail)

    return DocumentClassification(is_medical_document=True, document_type=doc_type, reason=reason)
