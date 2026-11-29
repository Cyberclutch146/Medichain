"""Abuse, data-loss and untrusted-input guards: SMS limits, the phone token key, phone matching,
dependant erasure, model output, institution names, provider keys and a double confirm."""

import json
import uuid
from datetime import UTC, datetime
from types import SimpleNamespace

import pytest
from fastapi import HTTPException
from sqlalchemy import func, select

from app.core import chain as chainlib
from app.core.config import Settings, get_settings
from app.core.security import phone_otp_signing_secret
from app.db.models import ChainRegistration, Document, PhoneOtpChallenge, UserKey
from app.db.session import SessionLocal
from app.modules import assistant, chain, classifier, ocr, phone_auth
from scripts.verify_staging import validate_staging_settings

from .conftest import auth, make_token
from .test_documents import PNG, upload

pytestmark = pytest.mark.anyio


@pytest.fixture
def env(monkeypatch):
    """Set environment variables for one test and drop the cached settings before and after."""

    def set_(**values: str) -> None:
        for key, value in values.items():
            monkeypatch.setenv(key, value)
        get_settings.cache_clear()

    yield set_
    monkeypatch.undo()
    get_settings.cache_clear()


@pytest.fixture
def twilio(env, monkeypatch):
    env(TWILIO_ACCOUNT_SID="AC_TEST", TWILIO_AUTH_TOKEN="t", TWILIO_FROM_NUMBER="+15550000000", PHONE_OTP_SECRET="test-only-phone-secret-0123456789ab")
    sent: list[dict] = []

    async def fake_send(**message):
        async with SessionLocal() as db:  # what a parallel request would see while this one waits on Twilio
            message["rows_saved"] = await db.scalar(select(func.count()).select_from(PhoneOtpChallenge))
        sent.append(message)

    monkeypatch.setattr(phone_auth, "_post_twilio_message", fake_send)
    return sent


def send(client, phone):
    return client.post("/api/v1/auth/phone/send", json={"phone": phone})


async def test_sms_limits_cover_all_numbers_and_are_saved_before_sending(client, twilio, monkeypatch):
    monkeypatch.setattr(phone_auth, "MAX_SENDS_PER_HOUR_ALL", 2)
    assert (await send(client, "+919800000001")).status_code == 200
    assert (await send(client, "+919800000002")).status_code == 200
    assert (await send(client, "+919800000003")).status_code == 429
    assert [m["rows_saved"] for m in twilio] == [1, 2]
    async with SessionLocal() as db:  # the refused request sent nothing, so it counts for nothing
        assert await db.scalar(select(func.count()).select_from(PhoneOtpChallenge)) == 2


async def test_a_failed_send_leaves_the_earlier_code_usable(client, twilio, monkeypatch):
    assert (await send(client, "+919800000001")).status_code == 200
    code = twilio[0]["body"].split("OTP: ")[1][:6]

    async def broken(**_):
        raise HTTPException(502, "Twilio is down")

    monkeypatch.setattr(phone_auth, "_post_twilio_message", broken)
    assert (await send(client, "+919800000001")).status_code == 502
    ok = await client.post("/api/v1/auth/phone/verify", json={"phone": "+919800000001", "code": code})
    assert ok.status_code == 200, ok.text


def test_phone_tokens_never_use_the_master_key():
    s = Settings(_env_file=None, master_kek="bWFzdGVy", phone_otp_secret=None)
    assert phone_otp_signing_secret(s) is None
    s = Settings(_env_file=None, twilio_account_sid="AC", phone_otp_secret=None)
    assert any("PHONE_OTP_SECRET" in e for e in validate_staging_settings(s))


@pytest.mark.parametrize("invite_first", [True, False])
async def test_invite_typed_without_the_country_code_reaches_the_caregiver(client, invite_first):
    patient, caregiver = make_token(), make_token(phone="+919800000042")

    async def invite():
        r = await client.post("/api/v1/care/invites", headers=auth(patient), json={"caregiver_phone": "9800000042"})
        assert r.status_code == 201, r.text
        return r.json()["id"]

    await client.get("/api/v1/me", headers=auth(patient))
    if invite_first:
        invite_id = await invite()
    await client.get("/api/v1/me", headers=auth(caregiver))
    if not invite_first:
        invite_id = await invite()
    incoming = (await client.get("/api/v1/care/relationships", headers=auth(caregiver))).json()["incoming_invites"]
    assert [i["id"] for i in incoming] == [invite_id]
    assert (await client.post(f"/api/v1/care/invites/{invite_id}/accept", headers=auth(caregiver))).status_code == 200


async def test_a_dependant_is_erased_explicitly_and_never_left_without_a_manager(client):
    guardian, stranger = make_token(), make_token()
    rel = (await client.post("/api/v1/care/dependants", headers=auth(guardian), json={"full_name": "Aarav (synthetic)"})).json()
    dep = rel["patient_id"]
    assert (await upload(client, guardian, data=PNG, name="scan.png", patient_id=dep)).status_code == 201

    assert (await client.delete(f"/api/v1/care/relationships/{rel['id']}", headers=auth(guardian))).status_code == 409
    assert (await client.delete(f"/api/v1/care/dependants/{dep}", headers=auth(stranger))).status_code == 404
    me = (await client.get("/api/v1/me", headers=auth(guardian))).json()
    assert (await client.delete(f"/api/v1/care/dependants/{me['id']}", headers=auth(guardian))).status_code == 404

    assert (await client.delete(f"/api/v1/care/dependants/{dep}", headers=auth(guardian))).status_code == 204
    async with SessionLocal() as db:
        assert await db.get(UserKey, uuid.UUID(dep)) is None
        assert await db.scalar(select(func.count()).select_from(Document)) == 0
    assert (await client.delete("/api/v1/me", headers=auth(guardian))).status_code == 204


def test_malformed_ocr_readings_are_skipped_or_flagged_never_a_crash():
    document = Document(id=uuid.uuid4(), patient_id=uuid.uuid4(), doc_date=None)
    run = uuid.uuid4()
    assert ocr._parse_ocr_payload(document=document, output={"observations": 7}, run_id=run) == []
    readings = [
        {"analyte_code": "hba1c", "value": "NaN", "unit": "%"},
        {"analyte_code": "creatinine", "value": 1.0, "confidence": "high"},
        {"analyte_code": "egfr", "value": 90, "page": float("inf")},
        {"analyte_code": "ldl", "value": 100, "unit": "x" * 80, "confidence": 95, "bbox": ["a"]},
    ]
    [kept] = ocr._parse_ocr_payload(document=document, output={"observations": readings}, run_id=run)
    assert kept.analyte_code == "ldl" and len(kept.unit) == 24 and kept.bbox is None
    assert kept.confidence == 0 and kept.needs_review


def test_a_model_sentence_is_shown_only_when_its_numbers_are_in_what_it_cites():
    result, report = uuid.uuid4(), uuid.uuid4()
    sources = {result: "HbA1c 8.1% < 7.0 12 Mar 2026", report: "Blood count Platelets 1,50,000"}

    def shown(text, cite=result):
        reply = {"sentences": [{"text": text, "cites": [str(cite)]}], "follow_ups": ["Is 5.2 good?", "What changed?"]}
        sentences, follow_ups = assistant._parse_openrouter_answer(json.dumps(reply), sources)
        assert follow_ups == (["What changed?"] if sentences else [])
        return bool(sentences)

    assert shown("Your HbA1c was 8.1% on 12 March 2026.")
    assert shown("Your platelets were 150000.", report)
    assert not shown("Your HbA1c was 5.2%.")
    assert not shown("Your HbA1c was .9%.")
    assert not shown("Your HbA1c was ५.२%.")


async def test_no_file_is_decrypted_for_a_model_the_gate_would_refuse(client, env, monkeypatch):
    env(OPENROUTER_API_KEY="sk-or-test")  # the default models are free tier: never sent patient data

    async def must_not_run(*_a, **_k):
        raise AssertionError("files were decrypted for a refused model")

    monkeypatch.setattr(assistant, "_load_document_context", must_not_run)
    token = make_token()
    await upload(client, token, data=PNG, name="scan.png")
    r = await client.post("/api/v1/assistant/query", headers=auth(token), json={"question": "What is my latest HbA1c?"})
    assert r.status_code == 200 and r.json()["mode"] == "rules"


async def test_lab_names_typed_by_a_patient_are_not_listed_to_others(client):
    asha, other = make_token(), make_token()
    r = await upload(client, asha, data=PNG, name="scan.png", issuer_name="Typed by one patient")
    assert r.status_code == 201, r.text
    assert (await client.get("/api/v1/institutions", headers=auth(other))).json() == []


def test_gemini_never_receives_another_providers_key():
    assert classifier._default_gemini_transport(Settings(_env_file=None, gemini_api_key=None, ai_api_key="ocr-provider-key")) is None


async def test_a_second_confirm_that_loses_the_race_still_answers(client, monkeypatch):
    token = make_token()
    doc_id = (await upload(client, token, data=PNG, name="scan.png")).json()["id"]
    async with SessionLocal() as db:  # the first request's registration, saved while the second was waiting
        db.add(ChainRegistration(document_id=uuid.UUID(doc_id), network="test", contract="0x" + "1" * 40, block_time=datetime.now(UTC)))
        await db.commit()
    fake_chain = SimpleNamespace(network="test", contract=SimpleNamespace(address="0x" + "1" * 40))
    monkeypatch.setattr(chainlib, "get_chain", lambda: fake_chain)
    monkeypatch.setattr(chain, "_register_or_recover", lambda *_: chainlib.Registration(tx_hash=None, block=None, block_time=1))
    r = await client.post(f"/api/v1/documents/{doc_id}/confirm", headers=auth(token))
    assert r.status_code == 200, r.text
    assert r.json()["registration"]["network"] == "test"
