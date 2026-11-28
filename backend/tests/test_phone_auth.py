"""Twilio SMS OTP authentication tests."""

import re
import uuid

import pytest
from sqlalchemy import select

from app.core.config import get_settings
from app.db.models import PhoneOtpChallenge, User
from app.db.session import SessionLocal
from app.modules import phone_auth

pytestmark = pytest.mark.anyio


async def test_twilio_phone_otp_send_verify_and_exchange_session(client, monkeypatch):
    monkeypatch.setenv("TWILIO_ACCOUNT_SID", "AC_TEST_SID")
    monkeypatch.setenv("TWILIO_API_KEY_SID", "SK_TEST_KEY")
    monkeypatch.setenv("TWILIO_API_KEY_SECRET", "test_api_key_secret")
    monkeypatch.setenv("TWILIO_FROM_NUMBER", "+17372212163")
    monkeypatch.setenv("PHONE_OTP_SECRET", "test-phone-otp-hmac-and-jwt-secret-key-32")
    get_settings.cache_clear()

    sent_payloads: list[dict] = []

    async def fake_twilio_send(*, account_sid: str, auth_user: str, auth_secret: str, from_number: str, to_number: str, body: str) -> None:
        sent_payloads.append(
            {
                "account_sid": account_sid,
                "auth_user": auth_user,
                "auth_secret": auth_secret,
                "from_number": from_number,
                "to_number": to_number,
                "body": body,
            }
        )

    monkeypatch.setattr(phone_auth, "_post_twilio_message", fake_twilio_send)
    try:
        # Reject invalid phone without +country code
        bad = await client.post("/api/v1/auth/phone/send", json={"phone": "743903"})
        assert bad.status_code == 422

        # Send OTP via Twilio
        r_send = await client.post("/api/v1/auth/phone/send", json={"phone": "+91 74390 33504"})
        assert r_send.status_code == 200, r_send.text
        assert r_send.json()["sent"] is True
        assert r_send.json()["phone"] == "+917439033504"
        assert len(sent_payloads) == 1
        sms = sent_payloads[0]
        assert sms["account_sid"] == "AC_TEST_SID"
        assert sms["auth_user"] == "SK_TEST_KEY"
        assert sms["auth_secret"] == "test_api_key_secret"
        assert sms["from_number"] == "+17372212163"
        assert sms["to_number"] == "+917439033504"
        assert "medichain verification otp" in sms["body"].lower()
        assert "don't share with anyone" in sms["body"].lower()
        otp_match = re.search(r"\b(\d{6})\b", sms["body"])
        assert otp_match is not None
        otp = otp_match.group(1)

        # OTP hash is stored in DB, never plaintext OTP
        async with SessionLocal() as db:
            ch = await db.scalar(select(PhoneOtpChallenge).where(PhoneOtpChallenge.phone == "+917439033504"))
            assert ch is not None and otp not in ch.otp_hash

        # Wrong OTP is rejected
        wrong = await client.post("/api/v1/auth/phone/verify", json={"phone": "+917439033504", "code": "000000"})
        assert wrong.status_code == 401

        # Correct OTP verifies and mints bearer token accepted by /auth/session/exchange & /me
        ok = await client.post("/api/v1/auth/phone/verify", json={"phone": "+917439033504", "code": otp})
        assert ok.status_code == 200, ok.text
        body = ok.json()
        assert body["token_type"] == "bearer"
        assert body["phone"] == "+917439033504"
        token = body["access_token"]

        ex = await client.post("/api/v1/auth/session/exchange", headers={"Authorization": f"Bearer {token}"})
        assert ex.status_code == 200, ex.text
        assert ex.json()["id"] == body["user_id"]
        assert ex.json()["phone"] == "+917439033504"

        # OTP is single-use
        replay = await client.post("/api/v1/auth/phone/verify", json={"phone": "+917439033504", "code": otp})
        assert replay.status_code == 401
    finally:
        for k in ("TWILIO_ACCOUNT_SID", "TWILIO_AUTH_TOKEN", "TWILIO_API_KEY_SID", "TWILIO_API_KEY_SECRET", "TWILIO_FROM_NUMBER", "PHONE_OTP_SECRET"):
            monkeypatch.delenv(k, raising=False)
        get_settings.cache_clear()


async def test_twilio_falls_back_to_auth_token_when_api_key_lacks_assertions(client, monkeypatch):
    from fastapi import HTTPException

    monkeypatch.setenv("TWILIO_ACCOUNT_SID", "AC_TEST_SID")
    monkeypatch.setenv("TWILIO_AUTH_TOKEN", "fallback_auth_token")
    monkeypatch.setenv("TWILIO_API_KEY_SID", "SK_RESTRICTED")
    monkeypatch.setenv("TWILIO_API_KEY_SECRET", "restricted_secret")
    monkeypatch.setenv("TWILIO_FROM_NUMBER", "+17372212163")
    monkeypatch.setenv("PHONE_OTP_SECRET", "test-phone-otp-hmac-and-jwt-secret-key-32")
    get_settings.cache_clear()

    attempts: list[tuple[str, str]] = []

    async def fake_send(*, account_sid: str, auth_user: str, auth_secret: str, from_number: str, to_number: str, body: str) -> None:
        attempts.append((auth_user, auth_secret))
        if auth_user.startswith("SK_"):
            raise HTTPException(502, "actor doesn't have any assertions")

    monkeypatch.setattr(phone_auth, "_post_twilio_message", fake_send)
    try:
        res = await client.post("/api/v1/auth/phone/send", json={"phone": "+917439033504"})
        assert res.status_code == 200, res.text
        assert attempts == [("SK_RESTRICTED", "restricted_secret"), ("AC_TEST_SID", "fallback_auth_token")]
    finally:
        for k in ("TWILIO_ACCOUNT_SID", "TWILIO_AUTH_TOKEN", "TWILIO_API_KEY_SID", "TWILIO_API_KEY_SECRET", "TWILIO_FROM_NUMBER", "PHONE_OTP_SECRET"):
            monkeypatch.delenv(k, raising=False)
        get_settings.cache_clear()


async def test_twilio_verify_service_send_and_check_flow(client, monkeypatch):
    monkeypatch.setenv("TWILIO_ACCOUNT_SID", "AC_TEST_SID")
    monkeypatch.setenv("TWILIO_AUTH_TOKEN", "test_auth_token")
    monkeypatch.setenv("TWILIO_VERIFY_SERVICE_SID", "VA_TEST_SERVICE")
    monkeypatch.setenv("PHONE_OTP_SECRET", "test-phone-otp-hmac-and-jwt-secret-key-32")
    get_settings.cache_clear()

    async def fake_start(*, verify_service_sid: str, auth_user: str, auth_secret: str, to_number: str) -> None:
        assert verify_service_sid == "VA_TEST_SERVICE"
        assert to_number == "+917439033504"

    async def fake_check(*, verify_service_sid: str, auth_user: str, auth_secret: str, to_number: str, code: str) -> bool:
        assert verify_service_sid == "VA_TEST_SERVICE"
        return code == "482910"

    monkeypatch.setattr(phone_auth, "_post_twilio_verify_start", fake_start)
    monkeypatch.setattr(phone_auth, "_post_twilio_verify_check", fake_check)
    try:
        r_send = await client.post("/api/v1/auth/phone/send", json={"phone": "+917439033504"})
        assert r_send.status_code == 200 and r_send.json()["sent"] is True

        bad = await client.post("/api/v1/auth/phone/verify", json={"phone": "+917439033504", "code": "000000"})
        assert bad.status_code == 401

        ok = await client.post("/api/v1/auth/phone/verify", json={"phone": "+917439033504", "code": "482910"})
        assert ok.status_code == 200, ok.text
        tok = ok.json()["access_token"]
        me = await client.get("/api/v1/me", headers={"Authorization": f"Bearer {tok}"})
        assert me.status_code == 200 and me.json()["phone"] == "+917439033504"
    finally:
        for k in ("TWILIO_ACCOUNT_SID", "TWILIO_AUTH_TOKEN", "TWILIO_VERIFY_SERVICE_SID", "PHONE_OTP_SECRET"):
            monkeypatch.delenv(k, raising=False)
        get_settings.cache_clear()


@pytest.fixture
def twilio_messages(monkeypatch):
    """Messages-API mode with a fake sender; yields the list of SMS bodies sent."""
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
    yield sent
    get_settings.cache_clear()


def _code(body: str) -> str:
    return re.search(r"\b(\d{6})\b", body).group(1)


async def test_only_five_guesses_count(client, twilio_messages):
    # The count is one UPDATE ... WHERE attempts < 5, so parallel guesses can't skip it. The test
    # database is one shared in-memory connection, where parallel requests can't be isolated, so
    # this checks the limit in sequence.
    phone = "+919811177777"
    await client.post("/api/v1/auth/phone/send", json={"phone": phone})
    code = _code(twilio_messages[-1])
    wrong = "000000" if code != "000000" else "111111"
    replies = [await client.post("/api/v1/auth/phone/verify", json={"phone": phone, "code": wrong}) for _ in range(10)]
    statuses = [r.status_code for r in replies]
    assert statuses == [401] * 5 + [429] * 5
    # The right code no longer helps once the guesses are used up.
    assert (await client.post("/api/v1/auth/phone/verify", json={"phone": phone, "code": code})).status_code == 429


async def test_a_code_works_once(client, twilio_messages):
    phone = "+919811188888"
    await client.post("/api/v1/auth/phone/send", json={"phone": phone})
    code = _code(twilio_messages[-1])
    assert (await client.post("/api/v1/auth/phone/verify", json={"phone": phone, "code": code})).status_code == 200
    assert (await client.post("/api/v1/auth/phone/verify", json={"phone": phone, "code": code})).status_code == 401


async def test_texts_to_one_number_are_capped_per_hour(client, twilio_messages):
    phone = "+919811199999"
    for _ in range(phone_auth.MAX_SENDS_PER_HOUR):
        assert (await client.post("/api/v1/auth/phone/send", json={"phone": phone})).status_code == 200
    assert (await client.post("/api/v1/auth/phone/send", json={"phone": phone})).status_code == 429
    assert len(twilio_messages) == phone_auth.MAX_SENDS_PER_HOUR


async def test_signing_up_again_by_phone_after_deleting_the_account_works(client, twilio_messages):
    phone = "+919811166666"

    async def sign_in_by_phone() -> dict:
        await client.post("/api/v1/auth/phone/send", json={"phone": phone})
        r = await client.post("/api/v1/auth/phone/verify", json={"phone": phone, "code": _code(twilio_messages[-1])})
        assert r.status_code == 200, r.text
        return r.json()

    first = await sign_in_by_phone()
    assert (await client.delete("/api/v1/me", headers={"Authorization": f"Bearer {first['access_token']}"})).status_code == 204
    second = await sign_in_by_phone()  # used to fail: the new id collided with the deleted row
    assert second["user_id"] != first["user_id"]
