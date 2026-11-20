"""Extraction slice (Implementation Plans §3.4 slice 3): read lab values from a PDF's text layer
with rules, never a model. Every value keeps its page and box; anything implausible or in an
unexpected unit waits for the patient (AI rule R3), and corrections keep the original (Tech Spec §6).

Scans (no text layer) get no values yet: OCR and a model fallback need the model gateway and
`model_runs` (AI Plan 06), a later slice."""

import io
import logging
import re
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime

import pdfplumber
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.policy import aware, readable_document
from app.core.security import current_user, require_role
from app.db.models import Document, Observation, ObservationRevision, User
from app.db.session import get_session
from app.modules import audit

router = APIRouter(tags=["extraction"])

# No PHI in logs (AGENTS.md §3.2): pdfminer logs the text it parses at DEBUG level.
logging.getLogger("pdfminer").setLevel(logging.WARNING)

METHOD = "pdf_text_rules"


@dataclass(frozen=True)
class Analyte:
    code: str
    aliases: tuple[str, ...]  # lower case, as labs print the test name
    unit: str  # the one unit stored; anything else is held for review
    plausible: tuple[float, float]  # outside this, the read is more likely wrong than the patient
    cv_a: float | None = None  # analytical imprecision, %; None: no significance check for this test
    cv_i: float | None = None  # within-person biological variation, %


# [VERIFY] cv_a/cv_i are demo values for synthetic data, not yet checked against the EFLM Biological
# Variation Database or a lab's stated imprecision (AI Plan 02 LB-1). Responses label them "demo".


# [ASSUMPTION] bounds are wide sanity limits for catching misreads, not reference ranges.
CATALOG = (
    Analyte("hba1c", ("hba1c", "glycated haemoglobin", "glycated hemoglobin", "hemoglobin a1c"), "%", (3, 20), 2.0, 1.5),
    Analyte("glucose_fasting", ("fasting blood sugar", "fasting glucose", "fasting plasma glucose", "fbs"), "mg/dL", (20, 1000), 2.5, 5.0),
    Analyte("glucose_pp", ("post-prandial sugar", "post prandial sugar", "post-prandial glucose", "ppbs"), "mg/dL", (20, 1000)),
    Analyte("creatinine", ("serum creatinine", "creatinine"), "mg/dL", (0.1, 20), 3.0, 4.5),
    Analyte("egfr", ("egfr",), "mL/min/1.73m2", (1, 200), 4.0, 5.0),
    Analyte("cholesterol_total", ("total cholesterol",), "mg/dL", (50, 600), 2.5, 5.0),
    Analyte("triglycerides", ("triglycerides",), "mg/dL", (10, 5000), 3.0, 20.0),
    Analyte("hdl", ("hdl cholesterol", "hdl"), "mg/dL", (5, 200), 3.0, 6.0),
    Analyte("ldl", ("ldl cholesterol", "ldl"), "mg/dL", (5, 500), 3.0, 7.0),
)
BY_ALIAS = {alias: a for a in CATALOG for alias in a.aliases}
BY_CODE = {a.code: a for a in CATALOG}
# Spellings labs use for the same unit; the stored value keeps the canonical form.
UNIT_SPELLINGS = {"mg/dl": "mg/dL", "%": "%", "ml/min/1.73m2": "mL/min/1.73m2", "ml/min/1.73 m2": "mL/min/1.73m2", "ml/min/1.73m²": "mL/min/1.73m2"}

NUMBER = re.compile(r"(?<![\w.])\d+(?:\.\d+)?")


def parse_range(text: str) -> tuple[float | None, float | None]:
    """'70 - 99' → (70, 99); '< 7.0' → (None, 7.0); '> 60' → (60, None); anything else → (None, None)."""
    nums = [float(n) for n in NUMBER.findall(text)]
    if not nums:
        return None, None
    if text.lstrip().startswith(("<", "≤")):
        return None, nums[0]
    if text.lstrip().startswith((">", "≥")):
        return nums[0], None
    return (nums[0], nums[1]) if len(nums) >= 2 else (None, None)


def flag_for(value: float, low: float | None, high: float | None) -> str | None:
    """Against the range the lab printed, nothing else; no range, no flag (AI rule R1)."""
    if low is None and high is None:
        return None
    if low is not None and value < low:
        return "low"
    if high is not None and value > high:
        return "high"
    return "normal"


def review(analyte: Analyte, value: float, unit: str) -> str | None:
    """Why a person must look at this value, or None."""
    if unit != analyte.unit:
        return f"The unit {unit or '(none)'} is not the expected {analyte.unit}"
    lo, hi = analyte.plausible
    if not lo <= value <= hi:
        return "Not a plausible value for this test; check the decimal point"
    return None


@dataclass
class Reading:
    analyte: Analyte
    value: float
    unit: str
    ref_low: float | None
    ref_high: float | None
    page: int
    bbox: list[float]


def read_line(text: str) -> tuple[Analyte, float, str, str] | None:
    """'Serum Creatinine 1.3 mg/dL 0.6 - 1.1' → (creatinine, 1.3, 'mg/dL', '0.6 - 1.1'). Unknown tests → None."""
    m = NUMBER.search(text)
    if not m:
        return None
    analyte = BY_ALIAS.get(re.sub(r"[^a-z0-9 \-]", "", text[: m.start()].lower()).strip())
    if analyte is None:
        return None
    rest = text[m.end() :].strip()
    first = rest.split(" ", 1)[0] if rest else ""
    is_unit = bool(first) and not NUMBER.fullmatch(first) and first[0] not in "<>≤≥-–"
    unit = UNIT_SPELLINGS.get(first.lower(), first) if is_unit else ""
    ref = rest[len(first) :].strip() if is_unit else rest
    return analyte, float(m.group()), unit, ref


def read_pdf(data: bytes) -> list[Reading]:
    """Every catalogued test found in the PDF's text layer, first occurrence only."""
    readings: dict[str, Reading] = {}
    with pdfplumber.open(io.BytesIO(data)) as pdf:
        for page_no, page in enumerate(pdf.pages, 1):
            for line in page.extract_text_lines():
                parsed = read_line(line["text"])
                if parsed and parsed[0].code not in readings:
                    analyte, value, unit, ref = parsed
                    low, high = parse_range(ref)
                    bbox = [round(line[k], 1) for k in ("x0", "top", "x1", "bottom")]
                    readings[analyte.code] = Reading(analyte, value, unit, low, high, page_no, bbox)
    return list(readings.values())


def observations_from(document: Document, data: bytes) -> list[Observation]:
    """Proposed observations for a freshly uploaded PDF; sets the document's extraction_status."""
    try:
        readings = read_pdf(data)
    except Exception:  # a malformed PDF still uploads; values can be added later
        document.extraction_status = "failed"
        return []
    document.extraction_status = "proposed" if readings else "manual"
    observed_at = datetime.combine(document.doc_date, datetime.min.time(), UTC) if document.doc_date else datetime.now(UTC)
    out = []
    for r in readings:
        reason = review(r.analyte, r.value, r.unit)
        out.append(
            Observation(
                document_id=document.id,
                patient_id=document.patient_id,
                analyte_code=r.analyte.code,
                value_num=r.value,
                unit=r.unit,
                ref_low=r.ref_low,
                ref_high=r.ref_high,
                flag=flag_for(r.value, r.ref_low, r.ref_high),
                observed_at=observed_at,
                method=METHOD,
                confidence=0.5 if reason else 0.95,
                source_page=r.page,
                bbox=r.bbox,
                needs_review=reason is not None,
                review_reason=reason,
            )
        )
    return out


class RevisionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    revision: int
    value_num: float
    unit: str
    reason: str | None
    created_at: datetime


class ObservationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    analyte_code: str
    value_num: float
    unit: str
    expected_unit: str = ""  # the test's catalogue unit: a correction must use it
    ref_low: float | None
    ref_high: float | None
    flag: str | None
    observed_at: datetime
    method: str
    confidence: float
    source_page: int
    bbox: list[float] | None
    status: str
    needs_review: bool
    review_reason: str | None
    user_corrected: bool
    revisions: list[RevisionOut] = []


class ExtractionOut(BaseModel):
    document_id: uuid.UUID
    extraction_status: str
    observations: list[ObservationOut]


async def _with_revisions(db: AsyncSession, obs: Observation) -> ObservationOut:
    revs = (await db.scalars(select(ObservationRevision).where(ObservationRevision.observation_id == obs.id).order_by(ObservationRevision.revision))).all()
    out = ObservationOut.model_validate(obs)
    out.observed_at = aware(obs.observed_at)
    out.expected_unit = BY_CODE[obs.analyte_code].unit
    out.revisions = [RevisionOut.model_validate(r) for r in revs]
    return out


@router.get("/documents/{document_id}/extraction", response_model=ExtractionOut)
async def read_extraction(document_id: uuid.UUID, user: User = Depends(current_user), db: AsyncSession = Depends(get_session)):
    document, consent_id = await readable_document(db, user, document_id)
    await audit.record(db, actor_id=user.id, patient_id=document.patient_id, document_id=document.id, action="view_extraction", consent_id=consent_id)
    await db.commit()
    rows = (await db.scalars(select(Observation).where(Observation.document_id == document.id).order_by(Observation.source_page, Observation.id))).all()
    return ExtractionOut(document_id=document.id, extraction_status=document.extraction_status, observations=[await _with_revisions(db, o) for o in rows])


class Correction(BaseModel):
    model_config = ConfigDict(extra="forbid")
    value_num: float | None = None
    unit: str | None = Field(None, max_length=24)
    reason: str | None = Field(None, max_length=200)


@router.patch("/observations/{observation_id}", response_model=ObservationOut)
async def correct_observation(
    observation_id: uuid.UUID, body: Correction, user: User = Depends(require_role("patient")), db: AsyncSession = Depends(get_session)
):
    """The patient fixes or accepts a value. The previous value is kept as a revision; the new one
    must use the test's unit and be plausible, so a correction can't introduce a misread."""
    obs = await db.get(Observation, observation_id)
    if obs is None or obs.patient_id != user.id:
        raise HTTPException(404, "Observation not found")
    analyte = BY_CODE[obs.analyte_code]
    value = obs.value_num if body.value_num is None else body.value_num
    unit = obs.unit if body.unit is None else UNIT_SPELLINGS.get(body.unit.lower(), body.unit)
    problem = review(analyte, value, unit)
    if problem:
        raise HTTPException(422, problem)

    count = await db.scalar(select(func.count()).select_from(ObservationRevision).where(ObservationRevision.observation_id == obs.id))
    db.add(ObservationRevision(observation_id=obs.id, revision=count + 1, value_num=obs.value_num, unit=obs.unit, reason=body.reason, actor_id=user.id))
    obs.value_num, obs.unit = value, unit
    obs.flag = flag_for(value, obs.ref_low, obs.ref_high)
    obs.needs_review, obs.review_reason, obs.user_corrected = False, None, True
    await audit.record(db, actor_id=user.id, patient_id=user.id, document_id=obs.document_id, action="correct_observation")
    await db.commit()
    return await _with_revisions(db, obs)
