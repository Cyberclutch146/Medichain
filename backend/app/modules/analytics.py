"""Analytics slice (Implementation Plans §3.4 slice 4, Tech Spec §7): one test's values over time,
and two reports side by side. Only confirmed values (AI rule R3); every number is plain arithmetic
on stored values (R1). Reads go through core/policy.py and are logged like any other read."""

import uuid
from datetime import UTC, date, datetime, time
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.policy import aware, readable_document, readable_scope
from app.core.security import current_user
from app.db.models import Observation, User
from app.db.session import get_session
from app.modules import audit
from app.modules.extraction import BY_CODE

router = APIRouter(prefix="/analytics", tags=["analytics"])


class Point(BaseModel):
    observation_id: uuid.UUID
    document_id: uuid.UUID
    observed_at: datetime
    value_num: float
    ref_low: float | None
    ref_high: float | None
    flag: str | None
    source_page: int
    bbox: list[float] | None


class SeriesOut(BaseModel):
    patient_id: uuid.UUID
    analyte: str
    unit: str  # confirmed values are always in the catalogue unit: confirm waits until each one is
    points: list[Point]


@router.get("/series", response_model=SeriesOut)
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

    q = select(Observation).where(Observation.patient_id == patient_id, Observation.analyte_code == analyte, Observation.status == "confirmed")
    if doc_ids is not None:
        q = q.where(Observation.document_id.in_(doc_ids))
    if from_:
        q = q.where(Observation.observed_at >= datetime.combine(from_, time.min, UTC))
    if to:
        q = q.where(Observation.observed_at <= datetime.combine(to, time.max, UTC))
    rows = (await db.scalars(q.order_by(Observation.observed_at, Observation.id))).all()

    await audit.record(db, actor_id=user.id, patient_id=patient_id, action="view_series", consent_id=consent_id)
    await db.commit()
    points = [
        Point(
            observation_id=o.id,
            document_id=o.document_id,
            observed_at=aware(o.observed_at),
            value_num=o.value_num,
            ref_low=o.ref_low,
            ref_high=o.ref_high,
            flag=o.flag,
            source_page=o.source_page,
            bbox=o.bbox,
        )
        for o in rows
    ]
    return SeriesOut(patient_id=patient_id, analyte=analyte, unit=BY_CODE[analyte].unit, points=points)


class CompareRow(BaseModel):
    analyte_code: str
    unit: str
    a_value: float
    b_value: float
    a_flag: str | None
    b_flag: str | None
    delta: float  # b − a
    direction: str  # up, down or same; whether that is better or worse is not ours to say


class CompareOut(BaseModel):
    a: uuid.UUID
    b: uuid.UUID
    rows: list[CompareRow]
    only_in_a: list[str]
    only_in_b: list[str]


async def _confirmed(db: AsyncSession, document_id: uuid.UUID) -> dict[str, Observation]:
    rows = await db.scalars(select(Observation).where(Observation.document_id == document_id, Observation.status == "confirmed"))
    return {o.analyte_code: o for o in rows}


@router.get("/compare", response_model=CompareOut)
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
        delta = float(Decimal(str(y.value_num)) - Decimal(str(x.value_num)))  # 7.4 − 8.1 is −0.7, not −0.6999…
        rows.append(
            CompareRow(
                analyte_code=code,
                unit=y.unit,
                a_value=x.value_num,
                b_value=y.value_num,
                a_flag=x.flag,
                b_flag=y.flag,
                delta=delta,
                direction="up" if delta > 0 else "down" if delta < 0 else "same",
            )
        )
    for doc, consent_id in ((doc_a, consent_a), (doc_b, consent_b)):
        await audit.record(db, actor_id=user.id, patient_id=doc.patient_id, document_id=doc.id, action="compare", consent_id=consent_id)
    await db.commit()
    return CompareOut(a=a, b=b, rows=rows, only_in_a=sorted(va.keys() - vb.keys()), only_in_b=sorted(vb.keys() - va.keys()))
