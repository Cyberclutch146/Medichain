"""Hindi explanations tests (C4): terminology-locked, R1 deterministic values & citations preserved."""

import pytest

from app.dev import make_pdf

from .conftest import auth, make_token
from .test_documents import upload

pytestmark = pytest.mark.anyio


async def test_significance_and_assistant_use_hindi_when_preferred_language_is_hi(client):
    asha = make_token()
    await client.post("/api/v1/auth/session/exchange", headers=auth(asha))
    r_prof = await client.put(
        "/api/v1/me/profile",
        headers=auth(asha),
        json={"full_name": "Asha Verma", "preferred_language": "hi"},
    )
    assert r_prof.status_code == 200 and r_prof.json()["preferred_language"] == "hi"

    d1 = (await upload(client, asha, data=make_pdf(["HbA1c 8.2 % < 7.0"]), name="jan.pdf", doc_date="2026-01-10")).json()["id"]
    d2 = (await upload(client, asha, data=make_pdf(["HbA1c 7.0 % < 7.0"]), name="sep.pdf", doc_date="2026-09-10")).json()["id"]
    assert (await client.post(f"/api/v1/documents/{d1}/confirm", headers=auth(asha))).status_code == 200
    assert (await client.post(f"/api/v1/documents/{d2}/confirm", headers=auth(asha))).status_code == 200

    sig = await client.get("/api/v1/analytics/significance?analyte=hba1c", headers=auth(asha))
    assert sig.status_code == 200, sig.text
    sig_body = sig.json()
    assert "सामान्य दिन-प्रतिदिन" in sig_body["text"]

    ans = await client.post(
        "/api/v1/assistant/query",
        headers=auth(asha),
        json={"question": "How has my HbA1c changed?"},
    )
    assert ans.status_code == 200, ans.text
    abody = ans.json()
    assert abody["scope_note"].startswith("मैं आपकी रिपोर्ट")
    joined = " ".join(s["text"] for s in abody["answer"])
    assert "7.0%" in joined and "8.2%" in joined
    assert "सामान्य दिन-प्रतिदिन" in joined
    assert all(len(s["cites"]) >= 1 for s in abody["answer"])

    # Emergency red-flag numbers stay exact (112 / 108) in Hindi
    urg = await client.post(
        "/api/v1/assistant/query",
        headers=auth(asha),
        json={"question": "सीने में दर्द हो रहा है"},
    )
    assert urg.status_code == 200
    ubody = urg.json()
    assert ubody["urgency"]["kind"] == "emergency"
    assert "112" in ubody["urgency"]["text"] and "108" in ubody["urgency"]["text"]

    # Refusals translate cleanly while preserving non-advisory policy
    ref = await client.post(
        "/api/v1/assistant/query",
        headers=auth(asha),
        json={"question": "Should I increase my dose?"},
    )
    assert ref.status_code == 200
    assert ref.json()["refusal"]["kind"] == "dosing"
    assert "खुराक" in ref.json()["refusal"]["text"]
