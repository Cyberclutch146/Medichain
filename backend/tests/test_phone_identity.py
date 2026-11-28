"""A phone number routes caregiver invites, lab reports and doctor grants, so only a verified
sign-in (or a checked SMS code) may set it."""

import pytest

from app.core.config import get_settings
from app.modules import phone_auth

from .conftest import auth, make_token
from .test_consents import sign_in

pytestmark = pytest.mark.anyio


async def test_a_phone_cannot_be_claimed_through_the_profile(client):
    mallory = make_token()
    await sign_in(client, mallory)
    r = await client.patch("/api/v1/me", headers=auth(mallory), json={"phone": "+919800000002"})
    assert r.status_code == 422
    assert (await client.get("/api/v1/me", headers=auth(mallory))).json()["phone"] is None


async def test_a_phone_invite_cannot_be_taken_by_someone_without_that_phone(client):
    patient, mallory = make_token(phone="+919800000001"), make_token()
    await sign_in(client, patient)
    await sign_in(client, mallory)
    invite = await client.post("/api/v1/care/invites", headers=auth(patient), json={"caregiver_phone": "+919800000077", "scope": "manage"})
    assert invite.status_code == 201

    await client.patch("/api/v1/me", headers=auth(mallory), json={"phone": "+919800000077"})  # refused
    assert (await client.get("/api/v1/care/relationships", headers=auth(mallory))).json()["incoming_invites"] == []
    accept = await client.post(f"/api/v1/care/invites/{invite.json()['id']}/accept", headers=auth(mallory))
    assert accept.status_code == 403


async def test_a_second_sign_in_with_a_taken_phone_does_not_get_it(client):
    first, second = make_token(phone="+919800000055"), make_token(phone="+91 98000 00055")
    await sign_in(client, first)
    await sign_in(client, second)
    assert (await client.get("/api/v1/me", headers=auth(first))).json()["phone"] == "+919800000055"
    assert (await client.get("/api/v1/me", headers=auth(second))).json()["phone"] is None


async def test_linking_a_phone_needs_its_sms_code(client, monkeypatch):
    monkeypatch.setenv("TWILIO_ACCOUNT_SID", "AC_TEST_SID")
    monkeypatch.setenv("TWILIO_API_KEY_SID", "SK_TEST_KEY")
    monkeypatch.setenv("TWILIO_API_KEY_SECRET", "test_api_key_secret")
    monkeypatch.setenv("TWILIO_FROM_NUMBER", "+17372212163")
    monkeypatch.setenv("PHONE_OTP_SECRET", "test-phone-otp-hmac-and-jwt-secret-key-32")
    get_settings.cache_clear()
    sent: list[str] = []

    async def fake_send(*, body: str, **_) -> None:
        sent.append(body)

    monkeypatch.setattr(phone_auth, "_post_twilio_message", fake_send)
    try:
        asha, other = make_token(), make_token(phone="+919811100000")
        await sign_in(client, asha)
        await sign_in(client, other)

        taken = await client.post("/api/v1/auth/phone/link", headers=auth(asha), json={"phone": "+919811100000", "code": "123456"})
        assert taken.status_code == 409

        await client.post("/api/v1/auth/phone/send", json={"phone": "+919811155555"})
        code = next(w for w in sent[-1].replace(".", " ").split() if w.isdigit() and len(w) == 6)
        wrong = await client.post("/api/v1/auth/phone/link", headers=auth(asha), json={"phone": "+919811155555", "code": "000000" if code != "000000" else "111111"})
        assert wrong.status_code == 401
        ok = await client.post("/api/v1/auth/phone/link", headers=auth(asha), json={"phone": "+919811155555", "code": code})
        assert ok.status_code == 200, ok.text
        assert ok.json()["phone"] == "+919811155555"
    finally:
        get_settings.cache_clear()
