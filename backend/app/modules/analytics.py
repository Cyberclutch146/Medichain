"""Analytics slice (Implementation Plans §3.4 slice 4, Tech Spec §7): one test's values over time,
two reports side by side, whether a change exceeds normal variation (RCV), and the
doctor's one-page summary. Only confirmed values (AI rule R3); every number is plain arithmetic
on stored values (R1). Reads go through core/policy.py and are logged like any other read."""

import math
import statistics
import uuid
from datetime import UTC, date, datetime, time
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.policy import active_consents, aware, consent_status, readable_document, readable_scope
from app.core.security import current_user, require_role
from app.db.models import Consent, Document, Observation, User
from app.db.session import get_session
from app.modules import audit
from app.modules.extraction import BY_CODE, CATALOG
from app.modules.i18n import PATIENT_TEXT_BY_LANG, patient_language

router = APIRouter(tags=["analytics"])


class Point(BaseModel):
    observation_id: uuid.UUID
    document_id: uuid.UUID
    observed_at: datetime
    value_num: float
    value_text: str | None  # as printed
    ref_text: str | None
    user_corrected: bool  # the patient changed what the cited page shows
    ref_low: float | None
    ref_high: float | None
    flag: str | None
    source_page: int
    bbox: list[float] | None


def _point(o: Observation) -> Point:
    return Point(
        observation_id=o.id,
        document_id=o.document_id,
        observed_at=aware(o.observed_at),
        value_num=o.value_num,
        value_text=o.value_text,
        ref_text=o.ref_text,
        user_corrected=o.user_corrected,
        ref_low=o.ref_low,
        ref_high=o.ref_high,
        flag=o.flag,
        source_page=o.source_page,
        bbox=o.bbox,
    )


def confirmed(patient_id: uuid.UUID, doc_ids: set[uuid.UUID] | None):
    """The patient's confirmed values (AI rule R3) within a scope from policy.readable_scope."""
    q = select(Observation).where(Observation.patient_id == patient_id, Observation.status == "confirmed")
    return q if doc_ids is None else q.where(Observation.document_id.in_(doc_ids))


def pct_change(a: float, b: float) -> float:
    return float(round((Decimal(str(b)) - Decimal(str(a))) / Decimal(str(a)) * 100, 1))


def change(a: float, b: float) -> tuple[float, str]:
    """(b − a, direction). Decimal so 7.4 − 8.1 is −0.7, not −0.6999…; better or worse is not ours to say."""
    delta = float(Decimal(str(b)) - Decimal(str(a)))
    return delta, "up" if delta > 0 else "down" if delta < 0 else "same"


class PersonalBaselineOut(BaseModel):
    count: int
    median: float
    spread: float
    band_low: float
    band_high: float
    outside_usual_band: bool


def personal_baseline(values: list[float]) -> PersonalBaselineOut | None:
    """Compute robust personal baseline (median ± 2.5 * MAD*1.4826) once >= 3 confirmed values exist."""
    if len(values) < 3:
        return None
    med = statistics.median(values)
    abs_devs = [abs(v - med) for v in values]
    mad_sigma = 1.4826 * statistics.median(abs_devs)
    low = round(med - 2.5 * mad_sigma, 2)
    high = round(med + 2.5 * mad_sigma, 2)
    latest = values[-1]
    outside = (latest < low or latest > high) if mad_sigma > 0 else (latest != med)
    return PersonalBaselineOut(
        count=len(values),
        median=round(med, 2),
        spread=round(mad_sigma, 2),
        band_low=low,
        band_high=high,
        outside_usual_band=outside,
    )


class SeriesOut(BaseModel):
    patient_id: uuid.UUID
    analyte: str
    unit: str  # confirmed values are always in the catalogue unit: confirm waits until each one is
    points: list[Point]
    personal_baseline: PersonalBaselineOut | None = None


@router.get("/analytics/series", response_model=SeriesOut)
async def read_series(
    analyte: str,
    patient_id: uuid.UUID | None = None,
    from_: date | None = Query(None, alias="from"),
    to: date | None = None,
    user: User = Depends(current_user),
    db: AsyncSession = Depends(get_session),
):
    if analyte not in BY_CODE:
        raise HTTPException(422, "Unknown test")
    if patient_id is None:
        if user.role == "doctor":
            raise HTTPException(422, "patient_id is required")
        patient_id = user.id
    doc_ids, consent_id = await readable_scope(db, user, patient_id)

    q = confirmed(patient_id, doc_ids).where(Observation.analyte_code == analyte)
    if from_:
        q = q.where(Observation.observed_at >= datetime.combine(from_, time.min, UTC))
    if to:
        q = q.where(Observation.observed_at <= datetime.combine(to, time.max, UTC))
    rows = (await db.scalars(q.order_by(Observation.observed_at, Observation.id))).all()

    await audit.record(
        db,
        actor_id=user.id,
        patient_id=patient_id,
        action="view_series",
        consent_id=consent_id,
        on_behalf_of=patient_id if (consent_id is None and user.id != patient_id) else None,
    )
    await db.commit()
    baseline = personal_baseline([o.value_num for o in rows])
    return SeriesOut(
        patient_id=patient_id,
        analyte=analyte,
        unit=BY_CODE[analyte].unit,
        points=[_point(o) for o in rows],
        personal_baseline=baseline,
    )


class CompareRow(BaseModel):
    analyte_code: str
    unit: str
    a_value: float
    b_value: float
    a_flag: str | None
    b_flag: str | None
    delta: float  # b − a
    direction: str  # up, down or same


class CompareOut(BaseModel):
    a: uuid.UUID
    b: uuid.UUID
    same_lab: bool | None = None
    rows: list[CompareRow]
    only_in_a: list[str]
    only_in_b: list[str]


async def _confirmed(db: AsyncSession, document_id: uuid.UUID) -> dict[str, Observation]:
    rows = await db.scalars(select(Observation).where(Observation.document_id == document_id, Observation.status == "confirmed"))
    return {o.analyte_code: o for o in rows}


@router.get("/analytics/compare", response_model=CompareOut)
async def compare_reports(a: uuid.UUID, b: uuid.UUID, user: User = Depends(current_user), db: AsyncSession = Depends(get_session)):
    if a == b:
        raise HTTPException(422, "Choose two different reports")
    doc_a, consent_a = await readable_document(db, user, a)
    doc_b, consent_b = await readable_document(db, user, b)
    if doc_a.patient_id != doc_b.patient_id:
        raise HTTPException(422, "Both reports must belong to the same patient")

    va, vb = await _confirmed(db, a), await _confirmed(db, b)
    rows = []
    for code in sorted(va.keys() & vb.keys()):
        x, y = va[code], vb[code]
        delta, direction = change(x.value_num, y.value_num)
        rows.append(
            CompareRow(
                analyte_code=code,
                unit=y.unit,
                a_value=x.value_num,
                b_value=y.value_num,
                a_flag=x.flag,
                b_flag=y.flag,
                delta=delta,
                direction=direction,
            )
        )
    for doc, consent_id in ((doc_a, consent_a), (doc_b, consent_b)):
        await audit.record(
            db,
            actor_id=user.id,
            patient_id=doc.patient_id,
            document_id=doc.id,
            action="compare",
            consent_id=consent_id,
            on_behalf_of=doc.patient_id if (consent_id is None and user.id != doc.patient_id) else None,
        )
    await db.commit()
    same_lab = (
        doc_a.issuer_inst_id == doc_b.issuer_inst_id
        if (doc_a.issuer_inst_id is not None and doc_b.issuer_inst_id is not None)
        else None
    )
    return CompareOut(a=a, b=b, same_lab=same_lab, rows=rows, only_in_a=sorted(va.keys() - vb.keys()), only_in_b=sorted(vb.keys() - va.keys()))


class SummaryTest(BaseModel):
    analyte_code: str
    name: str
    unit: str
    latest: Point
    previous: Point | None
    delta: float | None  # latest − previous
    direction: str | None
    values_count: int
    since_last_visit: bool = True
    significance_text: str | None = None
    same_lab: bool | None = None


class SummaryOut(BaseModel):
    patient_id: uuid.UUID
    full_name: str | None
    access_until: datetime
    last_visit_at: datetime | None = None
    new_since_last_visit: int = 0
    tests: list[SummaryTest]


@router.get("/doctor/patients/{patient_id}/summary", response_model=SummaryOut)
async def doctor_summary(patient_id: uuid.UUID, user: User = Depends(require_role("doctor")), db: AsyncSession = Depends(get_session)):
    """One page per patient: each test's latest confirmed value, the one before it and the change,
    every value citing its report and page. Lab-flagged tests first, then the catalogue order."""
    doc_ids, consent_id = await readable_scope(db, user, patient_id)
    prior_consents = (
        await db.scalars(
            select(Consent)
            .where(Consent.patient_id == patient_id, Consent.grantee_id == user.id)
            .order_by(Consent.expires_at.desc())
        )
    ).all()
    closed_ends = [
        aware(c.revoked_at) if c.revoked_at else aware(c.expires_at)
        for c in prior_consents
        if consent_status(c) in ("revoked", "expired")
    ]
    last_visit_at = max(closed_ends) if closed_ends else None

    q = confirmed(patient_id, doc_ids)
    all_obs = (await db.scalars(q.order_by(Observation.observed_at, Observation.id))).all()
    doc_map = (
        {
            d.id: d
            for d in await db.scalars(select(Document).where(Document.id.in_({o.document_id for o in all_obs})))
        }
        if all_obs
        else {}
    )
    by_test: dict[str, list[Observation]] = {}
    for o in all_obs:
        by_test.setdefault(o.analyte_code, []).append(o)

    tests = []
    for analyte in CATALOG:
        rows = by_test.get(analyte.code)
        if not rows:
            continue
        latest, previous = rows[-1], rows[-2] if len(rows) > 1 else None
        delta, direction = change(previous.value_num, latest.value_num) if previous else (None, None)
        is_new = last_visit_at is None or aware(latest.observed_at) > last_visit_at
        sig_text = None
        same_lab = None
        if previous is not None:
            dx, dy = doc_map.get(previous.document_id), doc_map.get(latest.document_id)
            if dx and dy and dx.issuer_inst_id is not None and dy.issuer_inst_id is not None:
                same_lab = dx.issuer_inst_id == dy.issuer_inst_id
            if analyte.cv_i is not None and analyte.cv_a is not None:
                pct = pct_change(previous.value_num, latest.value_num)
                r = rcv(analyte.cv_a, analyte.cv_i)
                sig_text = clinician_text(verdict(pct, r), pct, r)
        tests.append(
            SummaryTest(
                analyte_code=analyte.code,
                name=analyte.name,
                unit=analyte.unit,
                latest=_point(latest),
                previous=_point(previous) if previous else None,
                delta=delta,
                direction=direction,
                values_count=len(rows),
                since_last_visit=is_new,
                significance_text=sig_text,
                same_lab=same_lab,
            )
        )
    tests.sort(key=lambda t: t.latest.flag not in ("low", "high"))  # stable: catalogue order within each group

    patient = await db.get(User, patient_id)
    access_until = max(aware(c.expires_at) for c in await active_consents(db, patient_id, user.id))
    await audit.record(db, actor_id=user.id, patient_id=patient_id, action="view_summary", consent_id=consent_id)
    await db.commit()
    return SummaryOut(
        patient_id=patient_id,
        full_name=patient.full_name,
        access_until=access_until,
        last_visit_at=last_visit_at,
        new_since_last_visit=sum(1 for t in tests if t.since_last_visit),
        tests=tests,
    )


Z = 1.96  # two-sided 95 %


def rcv(cv_a: float, cv_i: float, z: float = Z) -> dict:
    """Reference Change Value in % (AI Plan 02 LB-1). Symmetric while variation is small; log-normal,
    so rises need more than falls, once within-person variation exceeds 10 %."""
    if cv_i <= 10:
        r = z * math.sqrt(2) * math.sqrt(cv_a**2 + cv_i**2)
        return {"method": "symmetric", "z": z, "up": r, "down": -r, "cv_a": cv_a, "cv_i": cv_i}
    sigma = math.sqrt(math.log((cv_a / 100) ** 2 + 1) + math.log((cv_i / 100) ** 2 + 1))
    k = z * math.sqrt(2) * sigma
    return {"method": "log_normal", "z": z, "up": (math.exp(k) - 1) * 100, "down": (math.exp(-k) - 1) * 100, "cv_a": cv_a, "cv_i": cv_i}


def verdict(pct_change: float, r: dict) -> str:
    if pct_change > r["up"]:
        return "exceeds_rcv_up"
    if pct_change < r["down"]:
        return "exceeds_rcv_down"
    return "within_rcv"


# Fixed wording (AI Plan 02 LB-1): the patient's never says better or worse; that judgement is the doctor's.
PATIENT_TEXT = {
    "exceeds_rcv_up": "This change is bigger than normal day-to-day variation.",
    "exceeds_rcv_down": "This change is bigger than normal day-to-day variation.",
    "within_rcv": "This change is within normal day-to-day variation.",
}


def clinician_text(v: str, pct: float, r: dict) -> str:
    band = f"±{r['up']:.1f}%" if r["method"] == "symmetric" else f"+{r['up']:.1f}% / {r['down']:.1f}%"
    return f"Δ {pct}% within RCV ({band})." if v == "within_rcv" else f"Δ {pct}% exceeds RCV ({band}, 95%)."


class Result(BaseModel):
    observation_id: uuid.UUID
    document_id: uuid.UUID
    value: float
    unit: str
    observed_at: datetime


class RcvOut(BaseModel):
    method: str
    z: float
    up: float
    down: float
    cv_a: float
    cv_a_source: str
    cv_i: float
    cv_i_source: str


class SignificanceOut(BaseModel):
    analyte: str
    from_: Result = Field(serialization_alias="from")
    to: Result
    pct_change: float
    rcv: RcvOut
    verdict: str
    comparability: dict[str, bool | None]
    text: str
    personal_baseline: PersonalBaselineOut | None = None


def _result(o: Observation) -> Result:
    return Result(observation_id=o.id, document_id=o.document_id, value=o.value_num, unit=o.unit, observed_at=aware(o.observed_at))


@router.get("/analytics/significance", response_model=SignificanceOut, response_model_by_alias=True)
async def read_significance(
    analyte: str,
    a: uuid.UUID | None = None,
    b: uuid.UUID | None = None,
    patient_id: uuid.UUID | None = None,
    user: User = Depends(current_user),
    db: AsyncSession = Depends(get_session),
):
    """Whether the change between two confirmed results of one test exceeds what measurement
    imprecision plus normal biological variation would produce. Defaults to the last two results."""
    test = BY_CODE.get(analyte)
    if test is None:
        raise HTTPException(422, "Unknown test")
    if test.cv_i is None:
        raise HTTPException(422, "No variation data for this test")
    if (a is None) != (b is None):
        raise HTTPException(422, "Give both a and b, or neither")
    if patient_id is None:
        if user.role == "doctor":
            raise HTTPException(422, "patient_id is required")
        patient_id = user.id
    doc_ids, consent_id = await readable_scope(db, user, patient_id)

    q = confirmed(patient_id, doc_ids)
    if a is None:
        q = q.where(Observation.analyte_code == analyte)
        last_two = (await db.scalars(q.order_by(Observation.observed_at.desc(), Observation.id.desc()).limit(2))).all()
        if len(last_two) < 2:
            raise HTTPException(422, "Needs two confirmed results of this test")
        x, y = last_two[1], last_two[0]
    else:
        found = {o.id: o for o in await db.scalars(q.where(Observation.id.in_([a, b])))}
        if a not in found or b not in found:
            raise HTTPException(404, "Result not found")
        x, y = found[a], found[b]
        if x.analyte_code != analyte or y.analyte_code != analyte:
            raise HTTPException(422, "Both results must be of the chosen test")

    pct = pct_change(x.value_num, y.value_num)
    r = rcv(test.cv_a, test.cv_i)
    v = verdict(pct, r)
    await audit.record(
        db,
        actor_id=user.id,
        patient_id=patient_id,
        action="view_significance",
        consent_id=consent_id,
        on_behalf_of=patient_id if (consent_id is None and user.id != patient_id) else None,
    )
    await db.commit()
    doc_x = await db.get(Document, x.document_id)
    doc_y = await db.get(Document, y.document_id)
    same_lab = (
        doc_x.issuer_inst_id == doc_y.issuer_inst_id
        if (doc_x is not None and doc_y is not None and doc_x.issuer_inst_id is not None and doc_y.issuer_inst_id is not None)
        else None
    )
    all_confirmed = (
        await db.scalars(
            confirmed(patient_id, doc_ids)
            .where(Observation.analyte_code == analyte)
            .order_by(Observation.observed_at, Observation.id)
        )
    ).all()
    baseline = personal_baseline([o.value_num for o in all_confirmed])
    lang = await patient_language(db, patient_id) if user.role != "doctor" else "en"
    return SignificanceOut(
        analyte=analyte,
        from_=_result(x),
        to=_result(y),
        pct_change=pct,
        rcv=RcvOut(
            **{k: round(val, 2) if k in ("up", "down") else val for k, val in r.items()},
            cv_a_source=test.cv_a_source or "default",
            cv_i_source=test.cv_i_source or "EFLM Biological Variation Database",
        ),
        verdict=v,
        comparability={"same_unit": x.unit == y.unit, "same_lab": same_lab},
        text=clinician_text(v, pct, r) if user.role == "doctor" else PATIENT_TEXT_BY_LANG[lang][v],
        personal_baseline=baseline,
    )
