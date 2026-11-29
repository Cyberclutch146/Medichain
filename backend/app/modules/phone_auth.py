"""Twilio SMS OTP authentication routes: Twilio Verify v2 (recommended) or Messages API + HMAC challenges."""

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
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import policy
from app.core.config import Settings, get_settings
from app.core.security import PHONE_OTP_ISSUER, current_user, normalize_phone, phone_otp_signing_secret
from app.db.models import PhoneOtpChallenge, User
from app.db.session import get_session
from app.modules.auth import Profile

router = APIRouter(prefix="/auth/phone", tags=["auth"])

_E164_RE = re.compile(r"^\+\d{8,15}$")
OTP_TTL_SECONDS = 600
MAX_ATTEMPTS = 5
MAX_SENDS_PER_HOUR = 5  # per number: each send is a paid SMS, and re-sending must not allow endless code-guessing
# shortcut: one cap across all numbers bounds the SMS bill, but a flood that fills it also blocks
# real sign-ins for an hour. Upgrade: a per-IP limit or CAPTCHA at the proxy before public launch.
MAX_SENDS_PER_HOUR_ALL = 200
SESSION_TTL_SECONDS = 7 * 24 * 3600


def _otp_hash(secret: str, phone: str, otp: str) -> str:
    return hmac.new(secret.encode("utf-8"), f"{phone}:{otp}".encode("utf-8"), hashlib.sha256).hexdigest()


def _twilio_auth_pairs(settings: Settings) -> list[tuple[str, str]]:
    pairs: list[tuple[str, str]] = []
    if settings.twilio_api_key_sid and settings.twilio_api_key_secret:
        pairs.append((settings.twilio_api_key_sid, settings.twilio_api_key_secret))
    if settings.twilio_account_sid and settings.twilio_auth_token:
        pairs.append((settings.twilio_account_sid, settings.twilio_auth_token))
    return pairs


async def _call_with_auth_fallback(settings: Settings, fn):
    pairs = _twilio_auth_pairs(settings)
    if not pairs:
        raise HTTPException(503, "Twilio SMS OTP is not configured on this server.")
    last_exc: HTTPException | None = None
    for idx, (auth_user, auth_secret) in enumerate(pairs):
        try:
            return await fn(auth_user=auth_user, auth_secret=auth_secret)
        except HTTPException as exc:
            last_exc = exc
            if idx + 1 < len(pairs) and exc.status_code in (401, 403, 502):
                continue
            raise
    if last_exc:
        raise last_exc


def _twilio_error_msg(resp: httpx.Response, fallback: str) -> str:
    try:
        return resp.json().get("message") or fallback
    except Exception:
        return fallback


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
            raise HTTPException(502, _twilio_error_msg(resp, f"Twilio rejected SMS request ({resp.status_code})"))


async def _post_twilio_verify_start(
    *,
    verify_service_sid: str,
    auth_user: str,
    auth_secret: str,
    to_number: str,
) -> None:
    url = f"https://verify.twilio.com/v2/Services/{verify_service_sid}/Verifications"
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.post(
            url,
            auth=(auth_user, auth_secret),
            data={"To": to_number, "Channel": "sms"},
        )
        if resp.status_code >= 400:
            raise HTTPException(502, _twilio_error_msg(resp, f"Twilio Verify failed ({resp.status_code})"))


async def _post_twilio_verify_check(
    *,
    verify_service_sid: str,
    auth_user: str,
    auth_secret: str,
    to_number: str,
    code: str,
) -> bool:
    url = f"https://verify.twilio.com/v2/Services/{verify_service_sid}/VerificationCheck"
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.post(
            url,
            auth=(auth_user, auth_secret),
            data={"To": to_number, "Code": code},
        )
        if resp.status_code == 404:
            return False
        if resp.status_code >= 400:
            raise HTTPException(502, _twilio_error_msg(resp, f"Twilio Verify check failed ({resp.status_code})"))
        body = resp.json()
        return body.get("status") == "approved" and bool(body.get("valid"))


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
    if not secret or not _twilio_auth_pairs(settings):
        raise HTTPException(503, "Twilio SMS OTP is not configured on this server.")

    verify_sid = settings.twilio_verify_service_sid
    if not verify_sid and not (settings.twilio_account_sid and settings.twilio_from_number):
        raise HTTPException(503, "Twilio SMS OTP is not configured on this server.")

    # One row per send, saved before the limits are counted and before Twilio is called, so
    # parallel requests see each other (counting first let a burst pass the limit). It starts
    # consumed; our own code goes live only once the SMS has gone out.
    now = policy.now()
    otp = f"{secrets.randbelow(900000) + 100000}"
    challenge = PhoneOtpChallenge(
        phone=phone,
        # Twilio Verify keeps its own code; its row only counts the send.
        otp_hash="twilio-verify" if verify_sid else _otp_hash(secret, phone, otp),
        attempts=0,
        expires_at=now + timedelta(seconds=OTP_TTL_SECONDS),
        consumed_at=now,
    )
    db.add(challenge)
    await db.commit()

    # expires_at = sent + TTL, so this selects the rows sent in the last hour.
    last_hour = PhoneOtpChallenge.expires_at > now + timedelta(seconds=OTP_TTL_SECONDS - 3600)
    to_number_count = await db.scalar(select(func.count()).select_from(PhoneOtpChallenge).where(PhoneOtpChallenge.phone == phone, last_hour))
    total_count = await db.scalar(select(func.count()).select_from(PhoneOtpChallenge).where(last_hour))
    if to_number_count > MAX_SENDS_PER_HOUR or total_count > MAX_SENDS_PER_HOUR_ALL:
        await db.delete(challenge)  # a refused request sent nothing, so it must not extend the wait
        await db.commit()
        reason = "Too many codes sent to this number." if to_number_count > MAX_SENDS_PER_HOUR else "Too many sign-in codes are being sent right now."
        raise HTTPException(429, f"{reason} Try again in an hour.")

    if verify_sid:
        await _call_with_auth_fallback(
            settings,
            lambda *, auth_user, auth_secret: _post_twilio_verify_start(
                verify_service_sid=verify_sid,
                auth_user=auth_user,
                auth_secret=auth_secret,
                to_number=phone,
            ),
        )
    else:
        sms_text = f"This is your MediChain verification OTP: {otp}. Don't share with anyone."
        await _call_with_auth_fallback(
            settings,
            lambda *, auth_user, auth_secret: _post_twilio_message(
                account_sid=settings.twilio_account_sid,
                auth_user=auth_user,
                auth_secret=auth_secret,
                from_number=settings.twilio_from_number,
                to_number=phone,
                body=sms_text,
            ),
        )
        # Only now retire the earlier code: a failed send leaves it usable.
        await db.execute(
            update(PhoneOtpChallenge).where(PhoneOtpChallenge.phone == phone, PhoneOtpChallenge.consumed_at.is_(None)).values(consumed_at=now)
        )
        challenge.consumed_at = None
        await db.commit()
    return PhoneSendOut(sent=True, phone=phone, expires_in_seconds=OTP_TTL_SECONDS)


async def check_code(db: AsyncSession, phone: str, code: str) -> None:
    """Raise unless `code` is the live SMS code for `phone` (Twilio Verify, or our own challenge)."""
    settings = get_settings()
    if not phone_otp_signing_secret(settings):
        raise HTTPException(503, "Phone OTP verification is not configured on this server.")

    if settings.twilio_verify_service_sid:
        ok = await _call_with_auth_fallback(
            settings,
            lambda *, auth_user, auth_secret: _post_twilio_verify_check(
                verify_service_sid=settings.twilio_verify_service_sid,
                auth_user=auth_user,
                auth_secret=auth_secret,
                to_number=phone,
                code=code,
            ),
        )
        if not ok:
            raise HTTPException(401, "Incorrect or expired SMS verification code.")
        return

    challenge = await db.scalar(
        select(PhoneOtpChallenge)
        .where(PhoneOtpChallenge.phone == phone, PhoneOtpChallenge.consumed_at.is_(None))
        .order_by(PhoneOtpChallenge.created_at.desc())
        .limit(1)
    )
    now = policy.now()
    if challenge is None or policy.aware(challenge.expires_at) <= now:
        raise HTTPException(401, "Incorrect or expired SMS verification code. Request a new code.")
    # Count this guess in one statement before comparing: read-then-write let parallel guesses
    # all see "0 attempts" and skip the limit.
    live = (PhoneOtpChallenge.id == challenge.id, PhoneOtpChallenge.consumed_at.is_(None))
    counted = await db.execute(
        update(PhoneOtpChallenge).where(*live, PhoneOtpChallenge.attempts < MAX_ATTEMPTS).values(attempts=PhoneOtpChallenge.attempts + 1)
    )
    await db.commit()
    if counted.rowcount != 1:
        raise HTTPException(429, "Too many incorrect OTP attempts. Please request a new SMS code.")

    expected_hash = _otp_hash(phone_otp_signing_secret(settings), phone, code)
    if not hmac.compare_digest(challenge.otp_hash, expected_hash):
        raise HTTPException(401, "Incorrect SMS verification code.")

    used = await db.execute(update(PhoneOtpChallenge).where(*live).values(consumed_at=now))
    if used.rowcount != 1:  # a parallel request used it first
        raise HTTPException(401, "Incorrect or expired SMS verification code. Request a new code.")


def _valid_input(raw_phone: str, raw_code: str) -> tuple[str, str]:
    phone, code = normalize_phone(raw_phone), raw_code.strip()
    if not _E164_RE.fullmatch(phone) or not code.isdigit():
        raise HTTPException(422, "Enter a valid mobile number and 6-digit SMS code.")
    return phone, code


@router.post("/verify", response_model=PhoneVerifyOut)
async def verify_phone_otp(body: PhoneVerifyIn, db: AsyncSession = Depends(get_session)) -> PhoneVerifyOut:
    phone, code = _valid_input(body.phone, body.code)
    settings = get_settings()
    secret = phone_otp_signing_secret(settings)
    await check_code(db, phone, code)

    user = await db.scalar(
        select(User).where(User.phone == phone, User.deleted_at.is_(None)).order_by(User.created_at.asc()).limit(1)
    )
    if user is None:
        user = User(
            id=uuid.uuid4(),  # not derived from the phone: a deleted account keeps its row and id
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


@router.post("/link", response_model=Profile)
async def link_phone(body: PhoneVerifyIn, user: User = Depends(current_user), db: AsyncSession = Depends(get_session)) -> User:
    """Attach a phone to a signed-in account (email sign-in) once its SMS code is checked."""
    phone, code = _valid_input(body.phone, body.code)
    holder = await db.scalar(select(User.id).where(User.phone == phone, User.deleted_at.is_(None)))
    if holder is not None and holder != user.id:
        raise HTTPException(409, "This phone number belongs to another account")
    await check_code(db, phone, code)
    user.phone = phone
    await db.commit()
    return user
