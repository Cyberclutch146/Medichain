"""Patient profile routes & consent matrix tests (A1)."""

import uuid
from datetime import UTC, datetime

import pytest

from app.db.models import CareRelationship, User
from app.db.session import SessionLocal

from .conftest import auth, make_token
from .test_consents import grant, sign_in

pytestmark = pytest.mark.anyio


async def test_profile_roundtrip_and_onboarding_flag(client):
    asha = make_token()
    initial = await client.get("/api/v1/me/profile", headers=auth(asha))
    assert initial.status_code == 200
    assert initial.json()["onboarding_complete"] is False
    assert initial.json()["preferred_language"] == "en"

    updated = await client.put(
        "/api/v1/me/profile",
        headers=auth(asha),
        json={
            "full_name": "Asha Sharma",
            "date_of_birth": "1982-04-15",
            "sex_at_birth": "female",
            "preferred_language": "hi",
            "abha_number": "12-3456-7890-1234",
            "tracked_conditions": ["type_2_diabetes"],
        },
    )
    assert updated.status_code == 200, updated.text
    body = updated.json()
    assert body["full_name"] == "Asha Sharma"
    assert body["date_of_birth"] == "1982-04-15"
    assert body["sex_at_birth"] == "female"
    assert body["preferred_language"] == "hi"
    assert body["abha_number"] == "12-3456-7890-1234"
    assert body["tracked_conditions"] == ["type_2_diabetes"]
    assert body["onboarding_complete"] is True

    fetched = (await client.get("/api/v1/me/profile", headers=auth(asha))).json()
    assert fetched == body

    # /me also reflects the updated full_name.
    me = (await client.get("/api/v1/me", headers=auth(asha))).json()
    assert me["full_name"] == "Asha Sharma"


async def test_profile_consent_matrix_patient_and_manage_caregiver_only(client):
    asha, rao, ravi, rahul, priya = (
        make_token(),
        make_token(role="doctor"),
        make_token(),
        make_token(),
        make_token(),
    )
    asha_id = uuid.UUID(await sign_in(client, asha))
    rao_id = await sign_in(client, rao)
    await sign_in(client, ravi)
    rahul_id = uuid.UUID(await sign_in(client, rahul))
    priya_id = uuid.UUID(await sign_in(client, priya))

    # Even a consented doctor cannot edit or read /me/profile for the patient.
    await grant(client, asha, rao_id)
    assert (await client.put("/api/v1/me/profile", params={"patient_id": str(asha_id)}, headers=auth(rao), json={"full_name": "Hacked"})).status_code == 403
    assert (await client.get("/api/v1/me/profile", params={"patient_id": str(asha_id)}, headers=auth(rao))).status_code == 403

    # A stranger patient cannot read or write Asha's profile.
    assert (await client.put("/api/v1/me/profile", params={"patient_id": str(asha_id)}, headers=auth(ravi), json={"full_name": "Hacked"})).status_code == 403
    assert (await client.get("/api/v1/me/profile", params={"patient_id": str(asha_id)}, headers=auth(ravi))).status_code == 403

    # Create a view caregiver (priya) and a manage caregiver (rahul).
    now = datetime.now(UTC)
    async with SessionLocal() as db:
        db.add_all(
            [
                CareRelationship(patient_id=asha_id, caregiver_id=priya_id, scope="view", created_by=asha_id, accepted_at=now),
                CareRelationship(patient_id=asha_id, caregiver_id=rahul_id, scope="manage", created_by=asha_id, accepted_at=now),
            ]
        )
        await db.commit()

    # View caregiver can read, cannot write.
    assert (await client.get("/api/v1/me/profile", params={"patient_id": str(asha_id)}, headers=auth(priya))).status_code == 200
    assert (await client.put("/api/v1/me/profile", params={"patient_id": str(asha_id)}, headers=auth(priya), json={"full_name": "Nope"})).status_code == 403

    # Manage caregiver can update the patient's profile, logged with on_behalf_of.
    r = await client.put(
        "/api/v1/me/profile",
        params={"patient_id": str(asha_id)},
        headers=auth(rahul),
        json={"full_name": "Asha Devi", "date_of_birth": "1958-01-10", "sex_at_birth": "female", "preferred_language": "hi"},
    )
    assert r.status_code == 200
    assert r.json()["full_name"] == "Asha Devi"
    assert r.json()["onboarding_complete"] is True
