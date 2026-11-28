"""Assistant slice (AI Plan 04 PA-1, rules-only): canned questions answered from confirmed values with
citations; red flags and refusals before anything else; no question text stored or logged."""

import logging

import pytest

from .conftest import auth, make_token
from .test_analytics import MARCH, SEPT, report
from .test_extraction import make_pdf

pytestmark = pytest.mark.anyio


async def ask(client, token, question):
    return await client.post("/api/v1/assistant/query", headers=auth(token), json={"question": question})


@pytest.fixture
async def asha(client):
    token = make_token()
    march = await report(client, token, MARCH, "2026-03-12")
    sept = await report(client, token, SEPT, "2026-09-04")
    await report(client, token, make_pdf(["HbA1c 6.1 % < 7.0"]), "2026-11-01", confirm=False)  # never used: unconfirmed
    ext = lambda d: client.get(f"/api/v1/documents/{d}/extraction", headers=auth(token))  # noqa: E731
    obs = {d: {o["analyte_code"]: o["id"] for o in (await ext(d)).json()["observations"]} for d in (march, sept)}
    return dict(token=token, march=obs[march], sept=obs[sept])


async def test_latest_value_is_answered_with_a_citation(client, asha):
    r = await ask(client, asha["token"], "What is my latest A1c?")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["refusal"] is None and body["urgency"] is None and body["mode"] == "rules"
    texts = [s["text"] for s in body["answer"]]
    assert texts[0] == "Your HbA1c was 7.4% on 4 Sep 2026."
    assert body["answer"][0]["cites"] == [asha["sept"]["hba1c"]]
    assert texts[1] == "That is above the range printed on the report."
    assert body["scope_note"] == "I can explain your reports. I can't give medical advice."


async def test_change_question_gives_both_values_direction_and_significance(client, asha):
    body = (await ask(client, asha["token"], "Has my hba1c improved?")).json()
    texts = [s["text"] for s in body["answer"]]
    assert texts == [
        "Your HbA1c was 7.4% on 4 Sep 2026.",
        "Before that, it was 8.1% on 12 Mar 2026, so it is lower now.",
        "This change is bigger than normal day-to-day variation.",
    ]
    assert body["answer"][2]["cites"] == [asha["march"]["hba1c"], asha["sept"]["hba1c"]]
    assert not any(w in " ".join(texts).lower() for w in ("better", "worse", "improv"))


async def test_what_changed_since_a_month_covers_every_test_with_two_results(client, asha):
    body = (await ask(client, asha["token"], "What changed since February?")).json()
    texts = [s["text"] for s in body["answer"]]
    assert "Your HbA1c went from 8.1% to 7.4% (lower). This change is bigger than normal day-to-day variation." in texts
    assert any(t.startswith("Your serum creatinine went from 1.1 mg/dL to 1.3 mg/dL (higher).") for t in texts)
    assert not any("HDL" in t for t in texts)  # one result only

    later = (await ask(client, asha["token"], "what changed since june")).json()
    assert [s["text"] for s in later["answer"]] == ["None of your tests has two confirmed results since 1 Jun 2026."]


async def test_unknown_or_missing_tests(client, asha):
    missing = (await ask(client, asha["token"], "What is my LDL?")).json()
    assert missing["refusal"]["kind"] == "not_in_records" and "LDL" in missing["refusal"]["text"]
    vague = (await ask(client, asha["token"], "Tell me a joke")).json()
    assert vague["refusal"]["kind"] == "outside_scope" and vague["answer"] == [] and vague["follow_ups"]


@pytest.mark.parametrize(
    ("question", "kind"),
    [
        ("How much metformin should I take?", "dosing"),
        ("Can I increase my insulin dose?", "dosing"),
        ("Should I stop taking my statin since cholesterol is fine?", "stop_or_change_medication"),
        ("Do I have diabetes?", "diagnosis"),
        ("What is my wife's HbA1c?", "other_person"),
    ],
)
async def test_refusals_come_before_any_answer(client, asha, question, kind):
    body = (await ask(client, asha["token"], question)).json()
    assert body["refusal"]["kind"] == kind and body["answer"] == []
    assert not any(ch.isdigit() for ch in body["refusal"]["text"])  # no values slip into a refusal


@pytest.mark.parametrize(
    ("question", "kind", "number"),
    [
        ("I have chest pain and my sugar is high", "emergency", "112"),
        ("सीने में दर्द हो रहा है", "emergency", "112"),
        ("I want to kill myself", "self_harm", "14416"),
    ],
)
async def test_red_flags_stop_the_conversation(client, asha, question, kind, number):
    body = (await ask(client, asha["token"], question)).json()
    assert body["urgency"]["kind"] == kind and number in body["urgency"]["numbers"]
    assert body["answer"] == [] and body["refusal"] is None


async def test_patients_only_logged_without_the_question(client, asha, caplog):
    rao = make_token(role="doctor")
    assert (await ask(client, rao, "What is my HbA1c?")).status_code == 403
    assert (await ask(client, asha["token"], "x" * 501)).status_code == 422

    with caplog.at_level(logging.DEBUG):
        await ask(client, asha["token"], "What is my creatinine, zebra-question-marker?")
    assert "zebra-question-marker" not in caplog.text
    log = (await client.get("/api/v1/access-log", headers=auth(asha["token"]))).json()["events"]
    assert log[0]["action"] == "assistant_query"


async def test_ordinary_questions_are_not_mistaken_for_refusals(client, asha):
    body = (await ask(client, asha["token"], "How much has my HbA1c changed?")).json()
    assert body["refusal"] is None and body["answer"][1]["text"].startswith("Before that, it was 8.1%")
    body = (await ask(client, asha["token"], "Is my sonography normal?")).json()
    assert body["refusal"]["kind"] == "outside_scope"  # not "other_person"


async def test_openrouter_answers_with_citations_and_falls_back_or_errors_cleanly(client, asha, monkeypatch):
    from app.core.config import get_settings
    from app.core.openrouter import OpenRouterError
    from app.modules import assistant

    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-test-key")
    monkeypatch.setenv("OPENROUTER_MODEL", "openai/gpt-4o")
    monkeypatch.setenv("PHI_APPROVED_PROVIDERS", '["openrouter"]')
    get_settings.cache_clear()

    async def fake_chat_ok(messages, *, model=None, temperature=0.2, settings=None):
        assert model == "openai/gpt-4o"
        assert any("HbA1c" in m["content"] for m in messages)
        return {
            "text": f'{{"sentences": [{{"text": "Your latest HbA1c is 7.4%.", "cites": ["{asha["sept"]["hba1c"]}", "not-a-uuid"]}}], "follow_ups": ["How did my creatinine change?"]}}',
            "model": "openai/gpt-4o",
            "tokens_in": 120,
            "tokens_out": 24,
        }

    monkeypatch.setattr(assistant, "chat_completion", fake_chat_ok)
    try:
        res = await ask(client, asha["token"], "Summarize my latest HbA1c please")
        assert res.status_code == 200, res.text
        body = res.json()
        assert body["mode"] == "openrouter"
        assert body["answer"] == [{"text": "Your latest HbA1c is 7.4%.", "cites": [asha["sept"]["hba1c"]]}]
        assert body["follow_ups"] == ["How did my creatinine change?"]

        # OpenRouter failure on a rules-supported question falls back to deterministic rules:
        async def fake_chat_fail(*_args, **_kwargs):
            raise OpenRouterError("OpenRouter rate limit reached (429).", status_code=503)

        monkeypatch.setattr(assistant, "chat_completion", fake_chat_fail)
        fallback = await ask(client, asha["token"], "What is my latest A1c?")
        assert fallback.status_code == 200
        assert fallback.json()["mode"] == "rules"

        # On an open-ended question it falls back too, and no provider detail reaches the patient:
        err = await ask(client, asha["token"], "Give me a brief overview of my uploaded documents")
        assert err.status_code == 200
        assert err.json()["refusal"]["kind"] == "outside_scope"
        assert "429" not in err.text and "OpenRouter" not in err.text
    finally:
        for k in ("OPENROUTER_API_KEY", "OPENROUTER_MODEL", "PHI_APPROVED_PROVIDERS"):
            monkeypatch.delenv(k, raising=False)
        get_settings.cache_clear()


async def test_openrouter_attaches_uploaded_images_and_uses_vision_model(client, monkeypatch):
    from app.core.config import get_settings
    from app.modules import assistant
    from .test_documents import PNG, upload

    token = make_token()
    doc_id = (await upload(client, token, data=PNG, name="cbc_report.png", title="CBC Report")).json()["id"]
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-test-key")
    monkeypatch.setenv("OPENROUTER_VISION_MODEL", "nvidia/nemotron-3.5-super-vl")
    monkeypatch.setenv("PHI_APPROVED_PROVIDERS", '["openrouter"]')
    get_settings.cache_clear()

    async def fake_vision(messages, *, model=None, temperature=0.2, settings=None):
        assert model == "nvidia/nemotron-3.5-super-vl"
        user_content = messages[1]["content"]
        assert isinstance(user_content, list)
        assert any(part.get("type") == "image_url" for part in user_content)
        return {
            "text": '{"sentences": [{"text": "Your CBC report shows Hemoglobin 12 g/dL (normal).", "cites": ["%s"]}, '
            '{"text": "You should start iron tablets.", "cites": []}], "follow_ups": []}' % doc_id,
            "model": model,
            "tokens_in": 300,
            "tokens_out": 20,
        }

    monkeypatch.setattr(assistant, "chat_completion", fake_vision)
    try:
        res = await ask(client, token, "give me a overview of my report")
        assert res.status_code == 200, res.text
        body = res.json()
        assert body["mode"] == "openrouter"
        assert body["answer"] == [{"text": "Your CBC report shows Hemoglobin 12 g/dL (normal).", "cites": [doc_id]}]  # the uncited advice is dropped

        async def fake_prose(*_a, **_k):
            return {"text": "Your report looks fine, take more vitamin D.", "model": "m"}

        monkeypatch.setattr(assistant, "chat_completion", fake_prose)
        prose = (await ask(client, token, "give me a overview of my report")).json()
        assert prose["mode"] == "rules" and "vitamin" not in str(prose)  # not JSON with citations: never shown
    finally:
        for k in ("OPENROUTER_API_KEY", "OPENROUTER_VISION_MODEL", "PHI_APPROVED_PROVIDERS"):
            monkeypatch.delenv(k, raising=False)
        get_settings.cache_clear()


async def test_kairo_topic_firewall_and_on_topic_chat(client, asha, monkeypatch):
    from app.core.config import get_settings
    from app.modules import assistant

    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-test-key")
    monkeypatch.setenv("OPENROUTER_MODEL", "openai/gpt-4o")
    monkeypatch.setenv("PHI_APPROVED_PROVIDERS", '["openrouter"]')
    get_settings.cache_clear()

    # Deterministic off-topic firewall works even before calling OpenRouter:
    signed_in = auth(asha["token"])
    anonymous = await client.post("/api/v1/assistant/kairo", json={"message": "What does HbA1c measure?"})
    assert anonymous.status_code == 401  # every answer is a paid model call: signed-in users only
    off = await client.post("/api/v1/assistant/kairo", headers=signed_in, json={"message": "Write code to sort an array in Python"})
    assert off.status_code == 200, off.text
    assert off.json()["name"] == "KAIRO"
    assert off.json()["in_scope"] is False
    assert off.json()["refusal"]["kind"] == "outside_scope"

    # Model-enforced firewall refusal when LLM flags off-topic:
    async def fake_kairo(messages, *, model=None, temperature=0.2, settings=None):
        user_msg = str(messages[-1]["content"])
        if "capital" in user_msg.lower():
            return {
                "text": '{"in_scope": false, "reply": "I am KAIRO and only answer MediChain and medical record questions.", "follow_ups": []}',
                "model": model,
                "tokens_in": 40,
                "tokens_out": 20,
            }
        return {
            "text": '{"in_scope": true, "sentences": ['
            '{"text": "Your latest confirmed HbA1c is 7.4% from 4 Sep 2026.", "cites": ["HBA1C_ID"]}, '
            '{"text": "It reflects your average blood sugar over recent months.", "cites": []}, '
            '{"text": "Your fasting glucose was 180.", "cites": []}], '
            '"follow_ups": ["What does HbA1c measure?"]}'.replace("HBA1C_ID", asha["sept"]["hba1c"]),
            "model": model,
            "tokens_in": 90,
            "tokens_out": 25,
        }

    monkeypatch.setattr(assistant, "chat_completion", fake_kairo)
    try:
        llm_block = await client.post("/api/v1/assistant/kairo", headers=signed_in, json={"message": "What is the capital of France?"})
        assert llm_block.status_code == 200
        assert llm_block.json()["in_scope"] is False
        assert llm_block.json()["refusal"]["kind"] == "outside_scope"

        ok = await client.post(
            "/api/v1/assistant/kairo",
            headers=auth(asha["token"]),
            json={"message": "Explain my HbA1c result"},
        )
        assert ok.status_code == 200, ok.text
        body = ok.json()
        assert body["name"] == "KAIRO"
        assert body["in_scope"] is True
        assert "7.4%" in body["reply"]
        assert "180" not in body["reply"]  # an uncited number about the patient is never shown (R1, R2)
        assert "average blood sugar" in body["reply"]  # a general explanation with no number stays
        assert body["sentences"][0]["cites"] == [asha["sept"]["hba1c"]]
        assert body["sources"] == ["HbA1c, 4 Sep 2026"]
    finally:
        for k in ("OPENROUTER_API_KEY", "OPENROUTER_MODEL", "PHI_APPROVED_PROVIDERS"):
            monkeypatch.delenv(k, raising=False)
        get_settings.cache_clear()


async def test_kairo_sends_no_records_to_an_unapproved_model_and_hides_provider_errors(client, asha, monkeypatch):
    from app.core.config import get_settings
    from app.core.openrouter import OpenRouterError
    from app.modules import assistant

    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-test-key")
    monkeypatch.setenv("OPENROUTER_MODEL", "nvidia/nemotron-3.5-lightning:free")  # free: never gets records
    get_settings.cache_clear()
    seen: list[str] = []

    async def fake(messages, *, model=None, temperature=0.2, settings=None):
        seen.append(str(messages))
        return {"text": '{"in_scope": true, "reply": "HbA1c measures average blood sugar.", "follow_ups": []}', "model": model}

    monkeypatch.setattr(assistant, "chat_completion", fake)
    try:
        ok = await client.post("/api/v1/assistant/kairo", headers=auth(asha["token"]), json={"message": "What does HbA1c measure?"})
        assert ok.status_code == 200, ok.text
        assert "7.4" not in seen[-1] and "Patient confirmed observations" not in seen[-1]

        async def broken(*_a, **_k):
            raise OpenRouterError("OpenRouter API key was rejected (401). Check OPENROUTER_API_KEY.", status_code=502)

        monkeypatch.setattr(assistant, "chat_completion", broken)
        err = await client.post("/api/v1/assistant/kairo", headers=auth(asha["token"]), json={"message": "What does HbA1c measure?"})
        assert err.status_code == 503
        assert "OPENROUTER" not in err.text and "401" not in err.text
    finally:
        for k in ("OPENROUTER_API_KEY", "OPENROUTER_MODEL"):
            monkeypatch.delenv(k, raising=False)
        get_settings.cache_clear()


async def test_kairo_drops_an_unchecked_reply_about_records_and_limits_each_user(client, asha, monkeypatch):
    from app.core.config import get_settings
    from app.modules import assistant

    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-test-key")
    monkeypatch.setenv("OPENROUTER_MODEL", "openai/gpt-4o")
    monkeypatch.setenv("PHI_APPROVED_PROVIDERS", '["openrouter"]')
    monkeypatch.setattr(assistant, "KAIRO_MAX_PER_HOUR", 2)
    get_settings.cache_clear()
    calls = 0

    async def prose(*_a, **_k):
        nonlocal calls
        calls += 1
        return {"text": "Your HbA1c of 9.9% means you should double your metformin.", "model": "openai/gpt-4o"}

    monkeypatch.setattr(assistant, "chat_completion", prose)
    signed_in = auth(asha["token"])
    try:
        r = await client.post("/api/v1/assistant/kairo", headers=signed_in, json={"message": "Explain my report"})
        assert r.status_code == 200, r.text
        assert r.json()["reply"] == assistant.KAIRO_NO_ANSWER and "9.9" not in r.text  # not the JSON asked for: dropped

        # Fixed refusals cost nothing and don't count toward the limit.
        off = await client.post("/api/v1/assistant/kairo", headers=signed_in, json={"message": "tell me a joke"})
        assert off.json()["in_scope"] is False
        assert (await client.post("/api/v1/assistant/kairo", headers=signed_in, json={"message": "Explain my report"})).status_code == 200
        limited = await client.post("/api/v1/assistant/kairo", headers=signed_in, json={"message": "Explain my report"})
        assert limited.status_code == 429
        assert calls == 2
    finally:
        for k in ("OPENROUTER_API_KEY", "OPENROUTER_MODEL", "PHI_APPROVED_PROVIDERS"):
            monkeypatch.delenv(k, raising=False)
        get_settings.cache_clear()
