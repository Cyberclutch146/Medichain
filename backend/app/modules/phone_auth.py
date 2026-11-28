"""Twilio SMS OTP authentication routes: send 6-digit OTP via Twilio Messages API and verify."""

from __future__ import annotations

import hashlib
import hmac
import re
import secrets
import time
import uuid
from datetime import timedelta

import httpx
import jwt
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import policy
from app.core.config import get_settings
from app.core.security import PHONE_OTP_ISSUER, phone_otp_signing_secret
from app.db.models import PhoneOtpChallenge, User
from app.db.session import get_session
from app.modules.doctors import normalize_phone

router = APIRouter(prefix="/auth/phone", tags=["auth"])

_TWILIO_PHONE_NS = uuid.UUID("9c8a4b21-4e7d-48c2-9f12-2d8a6c4e1b09")
_E164_RE = re.compile(r"^\+\d{8,15}$")
OTP_TTL_SECONDS = 600
MAX_ATTEMPTS = 5
SESSION_TTL_SECONDS = 7 * 24 * 3600


def _otp_hash(secret: str, phone: str, otp: str) -> str:
    return hmac.new(secret.encode("utf-8"), f"{phone}:{otp}".encode("utf-8"), hashlib.sha256).hexdigest()


async def _post_twilio_message(
    *,
    account_sid: str,
    auth_user: str,
    auth_secret: str,
    from_number: str,
    to_number: str,
    body: str,
) -> None:
    url = f"https://api.twilio.com/2010-04-01/Accounts/{account_sid}/Messages.json"
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.post(
            url,
            auth=(auth_user, auth_secret),
            data={"To": to_number, "From": from_number, "Body": body},
        )
        if resp.status_code >= 400:
            try:
                msg = resp.json().get("message") or f"Twilio rejected SMS request ({resp.status_code})"
            except Exception:
                msg = f"Twilio rejected SMS request ({resp.status_code})"
            raise HTTPException(502, msg)


class PhoneSendIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    phone: str = Field(min_length=8, max_length=24)


class PhoneSendOut(BaseModel):
    sent: bool
    phone: str
    expires_in_seconds: int


class PhoneVerifyIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    phone: str = Field(min_length=8, max_length=24)
    code: str = Field(min_length=4, max_length=10)


class PhoneVerifyOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: uuid.UUID
    role: str
    phone: str


@router.post("/send", response_model=PhoneSendOut)
async def send_phone_otp(body: PhoneSendIn, db: AsyncSession = Depends(get_session)) -> PhoneSendOut:
    phone = normalize_phone(body.phone)
    if not _E164_RE.fullmatch(phone):
        raise HTTPException(422, "Enter a valid mobile number with country code, for example +917439033504.")

    settings = get_settings()
    secret = phone_otp_signing_secret(settings)
    has_api_key = bool(settings.twilio_api_key_sid and settings.twilio_api_key_secret)
    has_auth_token = bool(settings.twilio_auth_token)
    if not (settings.twilio_account_sid and (has_api_key or has_auth_token) and settings.twilio_from_number and secret):
        raise HTTPException(503, "Twilio SMS OTP is not configured on this server.")

    auth_user = settings.twilio_api_key_sid if has_api_key else settings.twilio_account_sid
    auth_secret = settings.twilio_api_key_secret if has_api_key else settings.twilio_auth_token

    otp = f"{secrets.randbelow(900000) + 100000}"
    now = policy.now()
    await db.execute(
        update(PhoneOtpChallenge)
        .where(PhoneOtpChallenge.phone == phone, PhoneOtpChallenge.consumed_at.is_(None))
        .values(consumed_at=now)
    )
    challenge = PhoneOtpChallenge(
        phone=phone,
        otp_hash=_otp_hash(secret, phone, otp),
        attempts=0,
        expires_at=now + timedelta(seconds=OTP_TTL_SECONDS),
    )
    db.add(challenge)
    await db.flush()

    sms_text = f"This is your MediChain verification OTP: {otp}. Don't share with anyone."
    try:
        await _post_twilio_message(
            account_sid=settings.twilio_account_sid,
            auth_user=auth_user,
            auth_secret=auth_secret,
            from_number=settings.twilio_from_number,
            to_number=phone,
            body=sms_text,
        )
    except HTTPException as exc:
        detail_low = str(exc.detail).lower()
        if has_api_key and has_auth_token and ("auth" in detail_low or "401" in detail_low):
            await _post_twilio_message(
                account_sid=settings.twilio_account_sid,
                auth_user=settings.twilio_account_sid,
                auth_secret=settings.twilio_auth_token,
                from_number=settings.twilio_from_number,
                to_number=phone,
                body=sms_text,
            )
        else:
            raise
    await db.commit()
    return PhoneSendOut(sent=True, phone=phone, expires_in_seconds=OTP_TTL_SECONDS)


@router.post("/verify", response_model=PhoneVerifyOut)
async def verify_phone_otp(body: PhoneVerifyIn, db: AsyncSession = Depends(get_session)) -> PhoneVerifyOut:
    phone = normalize_phone(body.phone)
    code = body.code.strip()
    if not _E164_RE.fullmatch(phone) or not code.isdigit():
        raise HTTPException(422, "Enter a valid mobile number and 6-digit SMS code.")

    settings = get_settings()
    secret = phone_otp_signing_secret(settings)
    if not secret:
        raise HTTPException(503, "Phone OTP verification is not configured on this server.")

    challenge = await db.scalar(
        select(PhoneOtpChallenge)
        .where(PhoneOtpChallenge.phone == phone, PhoneOtpChallenge.consumed_at.is_(None))
        .order_by(PhoneOtpChallenge.created_at.desc())
        .limit(1)
    )
    now = policy.now()
    if challenge is None or policy.aware(challenge.expires_at) <= now:
        raise HTTPException(401, "Incorrect or expired SMS verification code. Request a new code.")
    if challenge.attempts >= MAX_ATTEMPTS:
        raise HTTPException(429, "Too many incorrect OTP attempts. Please request a new SMS code.")

    expected_hash = _otp_hash(secret, phone, code)
    if not hmac.compare_digest(challenge.otp_hash, expected_hash):
        challenge.attempts += 1
        await db.commit()
        raise HTTPException(401, "Incorrect SMS verification code.")

    challenge.consumed_at = now
    user = await db.scalar(
        select(User).where(User.phone == phone, User.deleted_at.is_(None)).order_by(User.created_at.asc()).limit(1)
    )
    if user is None:
        user = User(
            id=uuid.uuid5(_TWILIO_PHONE_NS, phone),
            role="patient",
            phone=phone,
        )
        db.add(user)
        await db.flush()

    now_ts = int(time.time())
    claims = {
        "iss": PHONE_OTP_ISSUER,
        "sub": str(user.id),
        "aud": settings.jwt_audience,
        "phone": phone,
        "app_metadata": {"role": user.role},
        "iat": now_ts,
        "exp": now_ts + SESSION_TTL_SECONDS,
    }
    token = jwt.encode(claims, secret, algorithm="HS256")
    await db.commit()
    return PhoneVerifyOut(
        access_token=token,
        user_id=user.id,
        role=user.role,
        phone=phone,
    )
