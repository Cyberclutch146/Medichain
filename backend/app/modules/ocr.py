"""OCR extraction for image uploads & scanned PDFs (C2, AI rules R3, R5, R9, R10).

All OCR model calls go through `core/gateway.py` with `data_class` (`synthetic` vs `phi`).
When the gateway blocks PHI or upstream OCR fails, documents stay `manual` so patients can
review/enter values without disruption (AI rule R10).
"""

from __future__ import annotations

import base64
import math
import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import crypto, storage
from app.core.config import Settings, get_settings
from app.core.gateway import LOCAL, DataClass, GatewayBlockedError, TransportFn, invoke_model
from app.core.policy import readable_document, resolve_patient_target
from app.core.security import current_user
from app.db.models import Document, Observation, User
from app.db.session import get_session
from app.modules import audit, extraction

router = APIRouter(tags=["extraction"])

OCR_METHOD = "ocr_model"
LOW_CONFIDENCE_THRESHOLD = 0.85


def _parse_ocr_payload(
    *,
    document: Document,
    output: dict,
    run_id: uuid.UUID,
) -> list[Observation]:
    observed_at = datetime.combine(document.doc_date, datetime.min.time(), UTC) if document.doc_date else datetime.now(UTC)
    results: list[Observation] = []
    seen_codes: set[str] = set()

    # 1. Structured observations returned by an OCR/vision extractor
    items = output.get("observations")
    for item in items if isinstance(items, list) else []:
        if not isinstance(item, dict):
            continue
        code = str(item.get("analyte_code") or "").strip().lower()
        analyte = extraction.BY_CODE.get(code)
        if analyte is None or code in seen_codes:
            continue
        try:
            value_num = float(item["value"])
            conf = float(item.get("confidence", 0.75))
            page = min(max(1, int(item.get("page") or 1)), 10_000)
        except (KeyError, TypeError, ValueError, OverflowError):
            continue  # a malformed reading is skipped, never a failed upload (R10)
        if not math.isfinite(value_num):
            continue
        if not 0 <= conf <= 1:
            conf = 0.0  # NaN or a percentage: unknown confidence, so a person checks it
        raw_unit = str(item.get("unit") or "").strip()
        unit = extraction.UNIT_SPELLINGS.get(raw_unit.lower(), raw_unit)[:24]  # column width
        ref_text = str(item.get("ref_text") or "").strip()
        low, high = extraction.parse_range(ref_text)
        bbox = item.get("bbox")
        if not (isinstance(bbox, list) and len(bbox) == 4 and all(isinstance(n, (int, float)) and abs(n) < 1e6 for n in bbox)):
            bbox = None
        reason = extraction.review(analyte, value_num, unit)
        if reason is None and conf < LOW_CONFIDENCE_THRESHOLD:
            reason = "Read from scanned image (low OCR confidence); please confirm value"
        seen_codes.add(code)
        results.append(
            Observation(
                document_id=document.id,
                patient_id=document.patient_id,
                analyte_code=analyte.code,
                value_num=value_num,
                value_text=str(item.get("value_text") or item["value"])[:16],
                unit=unit,
                ref_text=ref_text[:40] if (low is not None or high is not None) else None,
                ref_low=low,
                ref_high=high,
                flag=extraction.flag_for(value_num, low, high),
                observed_at=observed_at,
                method=OCR_METHOD,
                confidence=round(conf, 3),
                source_page=page,
                bbox=bbox,
                needs_review=reason is not None,
                review_reason=reason,
                model_run_id=run_id,
            )
        )

    # 2. Fallback: parse OCR text lines using deterministic `extraction.read_line` rules
    raw_text = str(output.get("text") or "")
    for line in raw_text.splitlines():
        parsed = extraction.read_line(line.strip())
        if not parsed or parsed[0].code in seen_codes:
            continue
        analyte, value_text, unit, ref = parsed
        val = float(value_text)
        low, high = extraction.parse_range(ref)
        reason = extraction.review(analyte, val, unit) or "Read from scanned image; please confirm value"
        seen_codes.add(analyte.code)
        results.append(
            Observation(
                document_id=document.id,
                patient_id=document.patient_id,
                analyte_code=analyte.code,
                value_num=val,
                value_text=value_text[:16],
                unit=unit,
                ref_text=ref[:40] if (low is not None or high is not None) else None,
                ref_low=low,
                ref_high=high,
                flag=extraction.flag_for(val, low, high),
                observed_at=observed_at,
                method=OCR_METHOD,
                confidence=0.8,
                source_page=1,
                bbox=None,
                needs_review=True,
                review_reason=reason,
                model_run_id=run_id,
            )
        )
    return results


async def extract_scan_observations(
    db: AsyncSession,
    document: Document,
    data: bytes,
    *,
    data_class: DataClass = "phi",
    ocr_text: str | None = None,
    transport: TransportFn | None = None,
    settings: Settings | None = None,
) -> list[Observation]:
    """Run OCR through `gateway.invoke_model`; falls back to `manual` on block/error (AI rule R10)."""
    cfg = settings or get_settings()
    if cfg.ai_gateway_provider == "local" and transport is None and not ocr_text:
        return []

    payload = {
        "content_type": document.content_type,
        "byte_length": len(data),
        "content_b64": base64.b64encode(data).decode("ascii"),
        **({"text": ocr_text} if ocr_text else {}),
    }
    try:
        res = await invoke_model(
            db,
            purpose="ocr_extract",
            prompt_version="ocr-v1",
            payload=payload,
            data_class=data_class,
            provider=LOCAL if transport is None and not cfg.ai_endpoint_url else cfg.ai_gateway_provider,
            model_id=cfg.ai_model_id,
            transport=transport,
            settings=cfg,
        )
    except (GatewayBlockedError, Exception):
        document.extraction_status = "manual"
        return []

    obs = _parse_ocr_payload(document=document, output=res.output, run_id=res.run_id)
    document.extraction_status = "proposed" if obs else "manual"
    return obs


class OcrRequest(BaseModel):
    # No data_class here: a patient's document is PHI, and the caller must not be able to say otherwise.
    ocr_text: str | None = Field(None, max_length=20000)


@router.post("/documents/{document_id}/ocr", response_model=extraction.ExtractionOut)
async def run_document_ocr(
    document_id: uuid.UUID,
    body: OcrRequest | None = None,
    user: User = Depends(current_user),
    db: AsyncSession = Depends(get_session),
) -> extraction.ExtractionOut:
    document, consent_id = await readable_document(db, user, document_id)
    if consent_id is not None:
        raise HTTPException(403, "Only the patient or a managing caregiver can run OCR")
    _, on_behalf = await resolve_patient_target(db, user, document.patient_id, require_manage=True)

    kek = await crypto.get_patient_kek(db, document.patient_id)
    ciphertext = await storage.get(document.storage_key)
    data = crypto.decrypt(crypto.unwrap_key(kek, document.enc_dek), ciphertext, document.iv)
    req = body or OcrRequest()

    obs = await extract_scan_observations(
        db,
        document,
        data,
        data_class="phi",
        ocr_text=req.ocr_text,
    )
    if obs:
        await db.execute(
            delete(Observation).where(Observation.document_id == document.id, Observation.status == "proposed")
        )
        existing_codes = set(
            (await db.scalars(select(Observation.analyte_code).where(Observation.document_id == document.id))).all()
        )
        db.add_all([o for o in obs if o.analyte_code not in existing_codes])
    await audit.record(
        db,
        actor_id=user.id,
        patient_id=document.patient_id,
        document_id=document.id,
        action="ocr_extract",
        on_behalf_of=document.patient_id if on_behalf else None,
    )
    await db.commit()
    return await extraction.read_extraction(document_id, user=user, db=db)
