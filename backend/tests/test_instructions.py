"""Doctor review instructions & encrypted voice notes tests."""

import uuid
from datetime import UTC, datetime, timedelta

import pytest

from app.db.models import Consent, DoctorProfile, User
from app.db.session import SessionLocal

from .conftest import auth, make_token

pytestmark = pytest.mark.anyio


async def _seed_verified_doctor_with_consent(client):
    patient_id = uuid.uuid4()
    doctor_id = uuid.uuid4()
    patient_tok = make_token(str(patient_id), role="patient", email="patient@example.com")
    doctor_tok = make_token(str(doctor_id), role="doctor", email="doc@example.com")

    # Sync users via /me first.
    await client.get("/api/v1/me", headers=auth(patient_tok))
    await client.get("/api/v1/me", headers=auth(doctor_tok))

    async with SessionLocal() as db:
        doc_user = await db.get(User, doctor_id)
        assert doc_user is not None
        doc_user.full_name = "Dr. Ani Agarwal"
        doc_user.role = "doctor"
        db.add(
            DoctorProfile(
                user_id=doctor_id,
                registration_number="NMC-456",
                council="NMC",
                verification_status="verified",
                verified_at=datetime.now(UTC),
                share_code="DR-TEST99",
            )
        )
        db.add(
            Consent(
                patient_id=patient_id,
                grantee_id=doctor_id,
                all_documents=True,
                starts_at=datetime.now(UTC) - timedelta(minutes=1),
                expires_at=datetime.now(UTC) + timedelta(days=7),
            )
        )
        await db.commit()

    return str(patient_id), patient_tok, str(doctor_id), doctor_tok


async def test_doctor_sends_text_and_voice_instruction_and_patient_reads_and_listens(client):
    patient_id, patient_tok, _doctor_id, doctor_tok = await _seed_verified_doctor_with_consent(client)
    audio_bytes = b"\x1a\x45\xdf\xa3fake-webm-audio-payload"

    created = await client.post(
        f"/api/v1/doctor/patients/{patient_id}/instructions",
        headers=auth(doctor_tok),
        data={"message": "Continue current dose and repeat HbA1c in 3 months.", "duration_sec": "4"},
        files={"audio": ("voice-note.webm", audio_bytes, "audio/webm")},
    )
    assert created.status_code == 201, created.text
    body = created.json()
    assert body["doctor_name"] == "Dr. Ani Agarwal"
    assert body["message"] == "Continue current dose and repeat HbA1c in 3 months."
    assert body["has_audio"] is True
    assert body["audio_duration_sec"] == 4

    # Doctor sees it in their instruction thread.
    doc_list = await client.get(f"/api/v1/doctor/patients/{patient_id}/instructions", headers=auth(doctor_tok))
    assert doc_list.status_code == 200 and len(doc_list.json()) == 1

    # Patient sees it on their dashboard and can stream the decrypted voice note.
    pat_list = await client.get("/api/v1/instructions", headers=auth(patient_tok))
    assert pat_list.status_code == 200 and len(pat_list.json()) == 1
    assert pat_list.json()[0]["id"] == body["id"]

    audio_resp = await client.get(f"/api/v1/instructions/{body['id']}/audio", headers=auth(patient_tok))
    assert audio_resp.status_code == 200
    assert audio_resp.content == audio_bytes
    assert audio_resp.headers["content-type"] == "audio/webm"

    # Unrelated stranger cannot access the voice note.
    stranger = make_token()
    assert (await client.get(f"/api/v1/instructions/{body['id']}/audio", headers=auth(stranger))).status_code == 404
