"""Doctor review notes and encrypted voice instructions sent to patients."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, HTTPException, Response, UploadFile
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import crypto, policy, storage
from app.core.security import current_user, require_role
from app.db.models import DoctorInstruction, User
from app.db.session import get_session
from app.modules import audit

router = APIRouter(tags=["instructions"])

MAX_AUDIO_BYTES = 10 * 1024 * 1024
ALLOWED_AUDIO_TYPES = {
    "audio/webm",
    "audio/ogg",
    "audio/mp4",
    "audio/mpeg",
    "audio/wav",
    "audio/x-wav",
    "audio/aac",
    "video/webm",  # some Chromium MediaRecorder builds tag audio-only webm as video/webm
}


class InstructionOut(BaseModel):
    id: uuid.UUID
    patient_id: uuid.UUID
    doctor_id: uuid.UUID
    doctor_name: str | None = None
    message: str | None = None
    has_audio: bool = False
    audio_content_type: str | None = None
    audio_duration_sec: int | None = None
    created_at: datetime


async def _to_out(db: AsyncSession, rows: list[DoctorInstruction]) -> list[InstructionOut]:
    doc_ids = {r.doctor_id for r in rows}
    doctors = (
        {u.id: u.full_name for u in await db.scalars(select(User).where(User.id.in_(doc_ids)))}
        if doc_ids
        else {}
    )
    return [
        InstructionOut(
            id=r.id,
            patient_id=r.patient_id,
            doctor_id=r.doctor_id,
            doctor_name=doctors.get(r.doctor_id) or "Consulting doctor",
            message=r.message,
            has_audio=bool(r.audio_storage_key),
            audio_content_type=r.audio_content_type,
            audio_duration_sec=r.audio_duration_sec,
            created_at=policy.aware(r.created_at),
        )
        for r in rows
    ]


async def _require_active_doctor_consent(db: AsyncSession, doctor: User, patient_id: uuid.UUID) -> None:
    if not await policy.is_verified_doctor(db, doctor):
        raise HTTPException(403, "Verified doctor role required")
    consents = await policy.active_consents(db, patient_id, doctor.id)
    if not consents:
        raise HTTPException(404, policy.NOT_FOUND)


@router.post("/doctor/patients/{patient_id}/instructions", status_code=201, response_model=InstructionOut)
async def create_doctor_instruction(
    patient_id: uuid.UUID,
    message: Annotated[str | None, Form(max_length=2000)] = None,
    duration_sec: Annotated[int | None, Form(ge=0, le=600)] = None,
    audio: Annotated[UploadFile | None, File()] = None,
    user: User = Depends(require_role("doctor")),
    db: AsyncSession = Depends(get_session),
) -> InstructionOut:
    await _require_active_doctor_consent(db, user, patient_id)
    clean_message = message.strip() if message else None
    if clean_message == "":
        clean_message = None

    audio_bytes: bytes | None = None
    audio_type: str | None = None
    if audio is not None:
        raw_type = (audio.content_type or "audio/webm").split(";", 1)[0].strip().lower()
        if raw_type not in ALLOWED_AUDIO_TYPES:
            raise HTTPException(400, "Unsupported audio format. Record or upload WEBM, OGG, MP4, MP3, or WAV audio.")
        audio_bytes = await audio.read(MAX_AUDIO_BYTES + 1)
        if len(audio_bytes) > MAX_AUDIO_BYTES:
            raise HTTPException(413, "Voice note is larger than the 10 MB limit")
        if len(audio_bytes) == 0:
            audio_bytes = None
        else:
            audio_type = "audio/webm" if raw_type == "video/webm" else raw_type

    if not clean_message and not audio_bytes:
        raise HTTPException(422, "Write an instruction message or record a voice note.")

    inst_id = uuid.uuid4()
    storage_key: str | None = None
    enc_dek: bytes | None = None
    iv: bytes | None = None

    if audio_bytes is not None:
        kek = await crypto.ensure_patient_kek(db, patient_id)
        dek = crypto.generate_key()
        ciphertext, iv = crypto.encrypt(dek, audio_bytes)
        storage_key = f"{patient_id}/instructions/{inst_id}"
        await storage.put(storage_key, ciphertext)
        enc_dek = crypto.wrap_key(kek, dek)

    row = DoctorInstruction(
        id=inst_id,
        patient_id=patient_id,
        doctor_id=user.id,
        message=clean_message,
        audio_storage_key=storage_key,
        audio_content_type=audio_type,
        audio_enc_dek=enc_dek,
        audio_iv=iv,
        audio_duration_sec=duration_sec if audio_bytes is not None else None,
    )
    db.add(row)
    await audit.record(
        db,
        actor_id=user.id,
        patient_id=patient_id,
        action="doctor_instruction",
    )
    await db.commit()
    await db.refresh(row)
    return (await _to_out(db, [row]))[0]


@router.get("/doctor/patients/{patient_id}/instructions", response_model=list[InstructionOut])
async def list_doctor_instructions(
    patient_id: uuid.UUID,
    user: User = Depends(require_role("doctor")),
    db: AsyncSession = Depends(get_session),
) -> list[InstructionOut]:
    await _require_active_doctor_consent(db, user, patient_id)
    rows = list(
        (
            await db.scalars(
                select(DoctorInstruction)
                .where(DoctorInstruction.patient_id == patient_id, DoctorInstruction.doctor_id == user.id)
                .order_by(DoctorInstruction.created_at.asc())
            )
        ).all()
    )
    return await _to_out(db, rows)


@router.get("/instructions", response_model=list[InstructionOut])
async def list_patient_instructions(
    patient_id: uuid.UUID | None = None,
    user: User = Depends(current_user),
    db: AsyncSession = Depends(get_session),
) -> list[InstructionOut]:
    target, _ = await policy.resolve_patient_target(db, user, patient_id, require_manage=False)
    rows = list(
        (
            await db.scalars(
                select(DoctorInstruction)
                .where(DoctorInstruction.patient_id == target.id)
                .order_by(DoctorInstruction.created_at.desc())
            )
        ).all()
    )
    return await _to_out(db, rows)


@router.get("/instructions/{instruction_id}/audio")
async def read_instruction_audio(
    instruction_id: uuid.UUID,
    user: User = Depends(current_user),
    db: AsyncSession = Depends(get_session),
) -> Response:
    row = await db.get(DoctorInstruction, instruction_id)
    if row is None or not row.audio_storage_key or not row.audio_enc_dek or not row.audio_iv:
        raise HTTPException(404, policy.NOT_FOUND)

    allowed = False
    if user.id == row.patient_id:
        allowed = True
    elif await policy.active_care_relationship(db, row.patient_id, user.id) is not None:
        allowed = True
    elif user.id == row.doctor_id and await policy.is_verified_doctor(db, user):
        allowed = bool(await policy.active_consents(db, row.patient_id, user.id))

    if not allowed:
        raise HTTPException(404, policy.NOT_FOUND)

    kek = await crypto.get_patient_kek(db, row.patient_id)
    dek = crypto.unwrap_key(kek, row.audio_enc_dek)
    plaintext = crypto.decrypt(dek, await storage.get(row.audio_storage_key), row.audio_iv)
    return Response(plaintext, media_type=row.audio_content_type or "audio/webm", headers={"Cache-Control": "no-store"})
