import time
import uuid

import pytest

from .conftest import auth, make_token

pytestmark = pytest.mark.anyio


async def test_exchange_creates_a_patient_by_default(client):
    sub = str(uuid.uuid4())
    r = await client.post("/api/v1/auth/session/exchange", headers=auth(make_token(sub)))
    assert r.status_code == 200
    body = r.json()
    assert body["id"] == sub
    assert body["role"] == "patient"
    assert body["email"] == "asha@example.com"


async def test_role_comes_from_server_controlled_app_metadata_only(client):
    doctor = make_token(role="doctor")
    assert (await client.post("/api/v1/auth/session/exchange", headers=auth(doctor))).json()["role"] == "doctor"

    # user_metadata is editable by the user, so a role there must be ignored.
    sneaky = make_token(user_metadata={"role": "admin"})
    assert (await client.post("/api/v1/auth/session/exchange", headers=auth(sneaky))).json()["role"] == "patient"

    unknown = make_token(role="superuser")
    assert (await client.post("/api/v1/auth/session/exchange", headers=auth(unknown))).json()["role"] == "patient"


async def test_exchange_is_idempotent_and_follows_role_changes(client):
    sub = str(uuid.uuid4())
    await client.post("/api/v1/auth/session/exchange", headers=auth(make_token(sub)))
    r = await client.post("/api/v1/auth/session/exchange", headers=auth(make_token(sub, role="lab")))
    assert r.json()["role"] == "lab"
    assert r.json()["id"] == sub


@pytest.mark.parametrize(
    "token",
    [
        "not-a-jwt",
        make_token(exp=int(time.time()) - 10),
        make_token(aud="anon"),
        make_token(sub="not-a-uuid"),
    ],
    ids=["garbage", "expired", "wrong-audience", "non-uuid-subject"],
)
async def test_bad_tokens_are_rejected_with_the_error_envelope(client, token):
    r = await client.post("/api/v1/auth/session/exchange", headers=auth(token))
    assert r.status_code == 401
    err = r.json()["error"]
    assert err["code"] == "unauthorized"
    assert err["request_id"]


async def test_wrong_signature_is_rejected(client):
    import jwt

    forged = jwt.encode({"sub": str(uuid.uuid4()), "aud": "authenticated", "exp": int(time.time()) + 60}, "another-secret-that-is-long-enough-123456", algorithm="HS256")
    assert (await client.get("/api/v1/me", headers=auth(forged))).status_code == 401


async def test_missing_token(client):
    r = await client.get("/api/v1/me")
    assert r.status_code == 401
    assert r.json()["error"]["code"] == "unauthorized"


async def test_me_read_and_update(client):
    token = make_token()
    me = await client.get("/api/v1/me", headers=auth(token))
    assert me.status_code == 200 and me.json()["full_name"] is None

    r = await client.patch("/api/v1/me", headers=auth(token), json={"full_name": "Asha Sharma", "phone": "+91 90000 00000"})
    assert r.status_code == 200
    assert r.json()["full_name"] == "Asha Sharma"
    assert (await client.get("/api/v1/me", headers=auth(token))).json()["phone"] == "+91 90000 00000"


async def test_me_update_cannot_change_role_or_id(client):
    token = make_token()
    r = await client.patch("/api/v1/me", headers=auth(token), json={"role": "admin"})
    assert r.status_code == 422
    assert r.json()["error"]["code"] == "validation_error"
    assert (await client.get("/api/v1/me", headers=auth(token))).json()["role"] == "patient"


async def test_request_id_is_echoed(client):
    r = await client.get("/api/v1/me", headers={"X-Request-ID": "req-123"})
    assert r.headers["X-Request-ID"] == "req-123"
    assert r.json()["error"]["request_id"] == "req-123"


async def test_exchange_syncs_phone_claim_from_phone_otp(client):
    sub = str(uuid.uuid4())
    r = await client.post("/api/v1/auth/session/exchange", headers=auth(make_token(sub, email=None, phone="+919876543210")))
    assert r.status_code == 200
    assert r.json()["phone"] == "+919876543210"
