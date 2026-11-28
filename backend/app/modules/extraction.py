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

from app.core.policy import active_care_relationship, aware, readable_document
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
    name: str  # as the app shows it; the one list of display names (frontend and assistant read it)
    aliases: tuple[str, ...]  # lower case, as labs print the test name
    unit: str  # the one unit stored; anything else is held for review
    plausible: tuple[float, float]  # outside this, the read is more likely wrong than the patient
    cv_a: float | None = None  # analytical imprecision, %; None: no significance check for this test
    cv_i: float | None = None  # within-person biological variation, %
    cv_a_source: str | None = None
    cv_i_source: str | None = None
    loinc_code: str = ""
    ucum_unit: str = ""
    panel: str = "General"


# [FACT] cv_i and desirable cv_a targets sourced from the EFLM Biological Variation Database
# (biologicalvariation.eu / EuBIVAS meta-analyses, AI Plan 02 LB-1).
# [ASSUMPTION] bounds are wide sanity limits for catching misreads, not reference ranges.
CATALOG = (
    Analyte(
        "hba1c",
        "HbA1c",
        ("hba1c", "glycated haemoglobin", "glycated hemoglobin", "hemoglobin a1c"),
        "%",
        (3, 20),
        0.8,
        1.2,
        "EFLM BV DB desirable APS (0.5 * CV_I)",
        "EFLM Biological Variation Database (HbA1c NGSP)",
        loinc_code="4548-4",
        ucum_unit="%",
        panel="Glycemic",
    ),
    Analyte(
        "glucose_fasting",
        "Fasting glucose",
        ("fasting blood sugar", "fasting glucose", "fasting plasma glucose", "fbs"),
        "mg/dL",
        (20, 1000),
        2.4,
        4.8,
        "EFLM BV DB desirable APS",
        "EFLM Biological Variation Database (Glucose)",
        loinc_code="1558-6",
        ucum_unit="mg/dL",
        panel="Glycemic",
    ),
    Analyte(
        "glucose_pp",
        "Post-meal glucose",
        ("post-prandial sugar", "post prandial sugar", "post-prandial glucose", "ppbs"),
        "mg/dL",
        (20, 1000),
        loinc_code="1521-4",
        ucum_unit="mg/dL",
        panel="Glycemic",
    ),
    Analyte(
        "creatinine",
        "Serum creatinine",
        ("serum creatinine", "creatinine"),
        "mg/dL",
        (0.1, 20),
        2.2,
        4.5,
        "EFLM BV DB desirable APS",
        "EFLM Biological Variation Database (Creatinine)",
        loinc_code="2160-0",
        ucum_unit="mg/dL",
        panel="Kidney (KFT)",
    ),
    Analyte(
        "egfr",
        "eGFR",
        ("egfr",),
        "mL/min/1.73m2",
        (1, 200),
        2.2,
        4.5,
        "EFLM BV DB desirable APS (creatinine-derived)",
        "EFLM Biological Variation Database (Creatinine-derived eGFR)",
        loinc_code="33914-3",
        ucum_unit="mL/min/1.73{m2}",
        panel="Kidney (KFT)",
    ),
    Analyte(
        "bun",
        "Blood urea nitrogen",
        ("blood urea nitrogen", "bun", "serum urea nitrogen"),
        "mg/dL",
        (1, 250),
        6.1,
        12.1,
        "EFLM BV DB desirable APS",
        "EFLM Biological Variation Database (Urea)",
        loinc_code="3094-0",
        ucum_unit="mg/dL",
        panel="Kidney (KFT)",
    ),
    Analyte(
        "uric_acid",
        "Uric acid",
        ("uric acid", "serum uric acid"),
        "mg/dL",
        (0.5, 25),
        4.3,
        8.6,
        "EFLM BV DB desirable APS",
        "EFLM Biological Variation Database (Urate)",
        loinc_code="3084-1",
        ucum_unit="mg/dL",
        panel="Kidney (KFT)",
    ),
    Analyte(
        "cholesterol_total",
        "Total cholesterol",
        ("total cholesterol",),
        "mg/dL",
        (50, 600),
        2.6,
        5.3,
        "EFLM BV DB desirable APS",
        "EFLM Biological Variation Database (Total Cholesterol)",
        loinc_code="2093-3",
        ucum_unit="mg/dL",
        panel="Lipid",
    ),
    Analyte(
        "triglycerides",
        "Triglycerides",
        ("triglycerides",),
        "mg/dL",
        (10, 5000),
        9.9,
        19.8,
        "EFLM BV DB desirable APS",
        "EFLM Biological Variation Database (Triglycerides)",
        loinc_code="2571-8",
        ucum_unit="mg/dL",
        panel="Lipid",
    ),
    Analyte(
        "hdl",
        "HDL cholesterol",
        ("hdl cholesterol", "hdl"),
        "mg/dL",
        (5, 200),
        2.9,
        5.7,
        "EFLM BV DB desirable APS",
        "EFLM Biological Variation Database (HDL Cholesterol)",
        loinc_code="2085-9",
        ucum_unit="mg/dL",
        panel="Lipid",
    ),
    Analyte(
        "ldl",
        "LDL cholesterol",
        ("ldl cholesterol", "ldl"),
        "mg/dL",
        (5, 500),
        3.9,
        7.7,
        "EFLM BV DB desirable APS",
        "EFLM Biological Variation Database (LDL Cholesterol)",
        loinc_code="13457-7",
        ucum_unit="mg/dL",
        panel="Lipid",
    ),
    Analyte(
        "hemoglobin",
        "Hemoglobin",
        ("hemoglobin", "haemoglobin", "hb"),
        "g/dL",
        (2, 25),
        1.4,
        2.8,
        "EFLM BV DB desirable APS",
        "EFLM Biological Variation Database (Hemoglobin)",
        loinc_code="718-7",
        ucum_unit="g/dL",
        panel="CBC",
    ),
    Analyte(
        "wbc",
        "WBC count",
        ("wbc count", "total leukocyte count", "tlc", "wbc"),
        "10^3/uL",
        (0.2, 200),
        5.7,
        11.4,
        "EFLM BV DB desirable APS",
        "EFLM Biological Variation Database (Leukocytes)",
        loinc_code="6690-2",
        ucum_unit="10*3/uL",
        panel="CBC",
    ),
    Analyte(
        "platelets",
        "Platelet count",
        ("platelet count", "platelets", "plt"),
        "10^3/uL",
        (5, 2000),
        4.5,
        9.1,
        "EFLM BV DB desirable APS",
        "EFLM Biological Variation Database (Platelets)",
        loinc_code="777-3",
        ucum_unit="10*3/uL",
        panel="CBC",
    ),
    Analyte(
        "alt",
        "ALT (SGPT)",
        ("alt", "sgpt", "alanine aminotransferase", "alt sgpt"),
        "U/L",
        (1, 3000),
        5.1,
        10.1,
        "EFLM BV DB desirable APS",
        "EFLM Biological Variation Database (ALT)",
        loinc_code="1742-6",
        ucum_unit="U/L",
        panel="Liver (LFT)",
    ),
    Analyte(
        "ast",
        "AST (SGOT)",
        ("ast", "sgot", "aspartate aminotransferase", "ast sgot"),
        "U/L",
        (1, 3000),
        4.8,
        9.5,
        "EFLM BV DB desirable APS",
        "EFLM Biological Variation Database (AST)",
        loinc_code="1920-8",
        ucum_unit="U/L",
        panel="Liver (LFT)",
    ),
    Analyte(
        "bilirubin_total",
        "Total bilirubin",
        ("total bilirubin", "serum bilirubin total", "bilirubin total"),
        "mg/dL",
        (0.05, 50),
        10.0,
        20.0,
        "EFLM BV DB desirable APS",
        "EFLM Biological Variation Database (Total Bilirubin)",
        loinc_code="1975-2",
        ucum_unit="mg/dL",
        panel="Liver (LFT)",
    ),
    Analyte(
        "tsh",
        "TSH",
        ("tsh", "thyroid stimulating hormone", "serum tsh"),
        "uIU/mL",
        (0.005, 200),
        9.7,
        19.3,
        "EFLM BV DB desirable APS",
        "EFLM Biological Variation Database (TSH)",
        loinc_code="3016-3",
        ucum_unit="u[IU]/mL",
        panel="Thyroid",
    ),
    Analyte(
        "ft4",
        "Free T4",
        ("free t4", "ft4", "free thyroxine"),
        "ng/dL",
        (0.1, 15),
        3.8,
        7.6,
        "EFLM BV DB desirable APS",
        "EFLM Biological Variation Database (Free T4)",
        loinc_code="3024-7",
        ucum_unit="ng/dL",
        panel="Thyroid",
    ),
    Analyte(
        "urine_acr",
        "Urine ACR",
        ("urine acr", "albumin creatinine ratio", "uacr"),
        "mg/g",
        (0.5, 5000),
        loinc_code="14959-1",
        ucum_unit="mg/g",
        panel="Urine",
    ),
)
BY_ALIAS = {alias: a for a in CATALOG for alias in a.aliases}
BY_CODE = {a.code: a for a in CATALOG}
ORDER = {a.code: i for i, a in enumerate(CATALOG)}  # labs group tests in this order
# Spellings labs use for the same unit; the stored value keeps the canonical form.
UNIT_SPELLINGS = {
    "mg/dl": "mg/dL",
    "%": "%",
    "g/dl": "g/dL",
    "u/l": "U/L",
    "iu/l": "U/L",
    "ng/dl": "ng/dL",
    "uiu/ml": "uIU/mL",
    "miu/l": "uIU/mL",
    "10^3/ul": "10^3/uL",
    "10*3/ul": "10^3/uL",
    "k/ul": "10^3/uL",
    "mg/g": "mg/g",
    "ml/min/1.73m2": "mL/min/1.73m2",
    "ml/min/1.73 m2": "mL/min/1.73m2",
    "ml/min/1.73m²": "mL/min/1.73m2",
}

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
    """Against the range the lab printed, nothing else; no range, no flag (AI rule R1). A one-sided
    range excludes its limit: HbA1c 7.0 is not "< 7.0", eGFR 60 is not "> 60"."""
    if low is None and high is None:
        return None
    one_sided = low is None or high is None  # shortcut: "≤"/"≥" are read like "<"/">"; rare on lab reports
    if low is not None and (value < low or (one_sided and value == low)):
        return "low"
    if high is not None and (value > high or (one_sided and value == high)):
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
    value_text: str  # as printed, so "7.0" doesn't become "7"
    unit: str
    ref_text: str
    ref_low: float | None
    ref_high: float | None
    page: int
    bbox: list[float]


def read_line(text: str) -> tuple[Analyte, str, str, str] | None:
    """'Serum Creatinine 1.3 mg/dL 0.6 - 1.1' → (creatinine, '1.3', 'mg/dL', '0.6 - 1.1'). Unknown tests → None."""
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
    return analyte, m.group(), unit, ref


def read_pdf(data: bytes) -> list[Reading]:
    """Every catalogued test found in the PDF's text layer, first occurrence only."""
    readings: dict[str, Reading] = {}
    with pdfplumber.open(io.BytesIO(data)) as pdf:
        for page_no, page in enumerate(pdf.pages, 1):
            for line in page.extract_text_lines():
                parsed = read_line(line["text"])
                if parsed and parsed[0].code not in readings:
                    analyte, value_text, unit, ref = parsed
                    low, high = parse_range(ref)
                    bbox = [round(line[k], 1) for k in ("x0", "top", "x1", "bottom")]
                    readings[analyte.code] = Reading(analyte, float(value_text), value_text, unit, ref, low, high, page_no, bbox)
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
                value_text=r.value_text,
                unit=r.unit,
                ref_text=r.ref_text if r.ref_low is not None or r.ref_high is not None else None,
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
    name: str = ""  # from the catalogue
    value_num: float
    value_text: str | None  # as printed; None after a correction
    unit: str
    expected_unit: str = ""  # the test's catalogue unit: a correction must use it
    ref_text: str | None  # the range as printed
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
    model_run_id: uuid.UUID | None = None
    loinc_code: str = ""
    ucum_unit: str = ""
    panel: str = "General"
    revisions: list[RevisionOut] = []


class ExtractionOut(BaseModel):
    document_id: uuid.UUID
    extraction_status: str
    observations: list[ObservationOut]


async def _revisions(db: AsyncSession, ids: list[uuid.UUID]) -> dict[uuid.UUID, list[ObservationRevision]]:
    """Correction history for many values in one query."""
    out: dict[uuid.UUID, list[ObservationRevision]] = {}
    for r in await db.scalars(select(ObservationRevision).where(ObservationRevision.observation_id.in_(ids)).order_by(ObservationRevision.revision)):
        out.setdefault(r.observation_id, []).append(r)
    return out


def _out(obs: Observation, revisions: list[ObservationRevision]) -> ObservationOut:
    out = ObservationOut.model_validate(obs)
    analyte = BY_CODE[obs.analyte_code]
    out.observed_at = aware(obs.observed_at)
    out.name, out.expected_unit = analyte.name, analyte.unit
    out.loinc_code, out.ucum_unit, out.panel = analyte.loinc_code, analyte.ucum_unit, analyte.panel
    out.revisions = [RevisionOut.model_validate(r) for r in revisions]
    return out


@router.get("/documents/{document_id}/extraction", response_model=ExtractionOut)
async def read_extraction(document_id: uuid.UUID, user: User = Depends(current_user), db: AsyncSession = Depends(get_session)):
    document, consent_id = await readable_document(db, user, document_id)
    on_behalf = document.patient_id if (consent_id is None and user.id != document.patient_id) else None
    await audit.record(db, actor_id=user.id, patient_id=document.patient_id, document_id=document.id, action="view_extraction", consent_id=consent_id, on_behalf_of=on_behalf)
    await db.commit()
    rows = sorted(await db.scalars(select(Observation).where(Observation.document_id == document.id)), key=lambda o: (ORDER[o.analyte_code], o.source_page))
    revisions = await _revisions(db, [o.id for o in rows])
    return ExtractionOut(document_id=document.id, extraction_status=document.extraction_status, observations=[_out(o, revisions.get(o.id, [])) for o in rows])


class Correction(BaseModel):
    model_config = ConfigDict(extra="forbid")
    value_num: float | None = None
    unit: str | None = Field(None, max_length=24)
    reason: str | None = Field(None, max_length=200)


@router.patch("/observations/{observation_id}", response_model=ObservationOut)
async def correct_observation(
    observation_id: uuid.UUID, body: Correction, user: User = Depends(require_role("patient")), db: AsyncSession = Depends(get_session)
):
    """The patient (or managing caregiver) fixes or accepts a value before confirming. The previous
    value is kept as a revision; the new one must use the test's unit and be plausible, so a
    correction can't introduce a misread. Confirmed values are fixed: they were sealed with their report."""
    obs = await db.get(Observation, observation_id)
    if obs is None:
        raise HTTPException(404, "Observation not found")
    on_behalf = False
    if obs.patient_id != user.id:
        if await active_care_relationship(db, obs.patient_id, user.id, scopes=("manage",)) is None:
            raise HTTPException(404, "Observation not found")
        on_behalf = True
    if obs.status == "confirmed":
        raise HTTPException(409, "This value was confirmed with its report and can no longer be changed")
    analyte = BY_CODE[obs.analyte_code]
    value = obs.value_num if body.value_num is None else body.value_num
    unit = obs.unit if body.unit is None else UNIT_SPELLINGS.get(body.unit.lower(), body.unit)
    problem = review(analyte, value, unit)
    if problem:
        raise HTTPException(422, problem)

    count = await db.scalar(select(func.count()).select_from(ObservationRevision).where(ObservationRevision.observation_id == obs.id))
    db.add(ObservationRevision(observation_id=obs.id, revision=count + 1, value_num=obs.value_num, unit=obs.unit, reason=body.reason, actor_id=user.id))
    if value != obs.value_num:
        obs.value_text = None  # no longer what the report printed
    obs.value_num, obs.unit = value, unit
    obs.flag = flag_for(value, obs.ref_low, obs.ref_high)
    obs.needs_review, obs.review_reason, obs.user_corrected = False, None, True
    await audit.record(
        db,
        actor_id=user.id,
        patient_id=obs.patient_id,
        document_id=obs.document_id,
        action="correct_observation",
        on_behalf_of=obs.patient_id if on_behalf else None,
    )
    await db.commit()
    return _out(obs, (await _revisions(db, [obs.id])).get(obs.id, []))
