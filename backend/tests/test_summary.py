"""Doctor summary slice: a one-page sheet of each test's latest confirmed value and its last change."""

import pytest

from .conftest import auth, make_token
from .test_analytics import MARCH, SEPT, report
from .test_consents import grant, sign_in
from .test_extraction import make_pdf

pytestmark = pytest.mark.anyio


async def summary(client, token, patient_id):
    return await client.get(f"/api/v1/doctor/patients/{patient_id}/summary", headers=auth(token))


async def test_summary_lists_latest_values_with_last_change_and_sources(client):
    asha, rao = make_token(), make_token(role="doctor")
    asha_id, rao_id = await sign_in(client, asha), await sign_in(client, rao)
    march = await report(client, asha, MARCH, "2026-03-12")
    sept = await report(client, asha, SEPT, "2026-09-04")
    await report(client, asha, make_pdf(["HbA1c 6.1 % < 7.0"]), "2026-11-01", confirm=False)  # unconfirmed: not shown
    await grant(client, asha, rao_id)

    r = await summary(client, rao, asha_id)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["patient_id"] == asha_id and body["access_until"]
    tests = {t["analyte_code"]: t for t in body["tests"]}
    assert set(tests) == {"hba1c", "creatinine", "hdl", "cholesterol_total"}

    hba1c = tests["hba1c"]
    assert (hba1c["latest"]["value_num"], hba1c["latest"]["flag"], hba1c["latest"]["document_id"]) == (7.4, "high", sept)
    assert hba1c["name"] == "HbA1c" and hba1c["latest"]["value_text"] == "7.4" and hba1c["latest"]["user_corrected"] is False
    assert hba1c["latest"]["source_page"] == 1 and hba1c["latest"]["observed_at"].startswith("2026-09-04")
    assert isinstance(hba1c["latest"]["bbox"], list) and len(hba1c["latest"]["bbox"]) == 4
    assert hba1c["significance_text"] and "RCV" in hba1c["significance_text"]
    assert (hba1c["previous"]["value_num"], hba1c["previous"]["document_id"]) == (8.1, march)
    assert (hba1c["delta"], hba1c["direction"], hba1c["values_count"]) == (-0.7, "down", 2)
    assert tests["hdl"]["previous"] is None and tests["hdl"]["delta"] is None and tests["hdl"]["values_count"] == 1

    order = [t["analyte_code"] for t in body["tests"]]
    assert order == ["hba1c", "creatinine", "cholesterol_total", "hdl"]  # lab-flagged first, then the catalogue order


async def test_summary_follows_consent_scope_and_is_logged(client):
    asha, rao = make_token(), make_token(role="doctor")
    asha_id, rao_id = await sign_in(client, asha), await sign_in(client, rao)
    march = await report(client, asha, MARCH, "2026-03-12")
    await report(client, asha, SEPT, "2026-09-04")
    await grant(client, asha, rao_id, document_ids=[march])

    tests = {t["analyte_code"]: t for t in (await summary(client, rao, asha_id)).json()["tests"]}
    assert tests["hba1c"]["latest"]["value_num"] == 8.1 and tests["hba1c"]["previous"] is None  # September not shared
    log = (await client.get("/api/v1/access-log", headers=auth(asha))).json()["events"]
    assert log[0]["action"] == "view_summary" and log[0]["consent_id"] is not None


async def test_summary_is_for_consented_doctors_only(client):
    asha, rao, other = make_token(), make_token(role="doctor"), make_token(role="doctor")
    asha_id, rao_id = await sign_in(client, asha), await sign_in(client, rao)
    await sign_in(client, other)
    await report(client, asha, SEPT, "2026-09-04")
    assert (await summary(client, rao, asha_id)).status_code == 404  # no consent yet
    await grant(client, asha, rao_id)
    assert (await summary(client, other, asha_id)).status_code == 404
    assert (await summary(client, asha, asha_id)).status_code == 403  # the patient has the dashboard, not this sheet


async def test_summary_without_confirmed_values_is_empty(client):
    asha, rao = make_token(), make_token(role="doctor")
    asha_id, rao_id = await sign_in(client, asha), await sign_in(client, rao)
    await report(client, asha, SEPT, "2026-09-04", confirm=False)
    await grant(client, asha, rao_id)
    assert (await summary(client, rao, asha_id)).json()["tests"] == []


async def test_a_value_the_patient_corrected_is_marked_for_the_doctor(client):
    asha, rao = make_token(), make_token(role="doctor")
    asha_id, rao_id = await sign_in(client, asha), await sign_in(client, rao)
    doc = await report(client, asha, make_pdf(["HbA1c 74 % < 7.0"]), "2026-11-10", confirm=False)
    obs = (await client.get(f"/api/v1/documents/{doc}/extraction", headers=auth(asha))).json()["observations"][0]
    await client.patch(f"/api/v1/observations/{obs['id']}", headers=auth(asha), json={"value_num": 7.4})
    assert (await client.post(f"/api/v1/documents/{doc}/confirm", headers=auth(asha))).status_code == 200
    await grant(client, asha, rao_id)
    latest = (await summary(client, rao, asha_id)).json()["tests"][0]["latest"]
    assert latest["user_corrected"] is True and latest["value_num"] == 7.4  # the cited page still says 74


async def test_summary_scopes_since_last_visit_from_prior_consent(client):
    asha, rao = make_token(), make_token(role="doctor")
    asha_id, rao_id = await sign_in(client, asha), await sign_in(client, rao)
    await report(client, asha, MARCH, "2026-03-12")
    # First visit consent, later revoked -> sets previous visit timestamp.
    first_c = (await grant(client, asha, rao_id)).json()["id"]
    await client.delete(f"/api/v1/consents/{first_c}", headers=auth(asha))

    # New report added in 2027 (after the revoked visit timestamp).
    await report(client, asha, make_pdf(["HbA1c 7.0 % < 7.0"]), "2027-01-15")
    await grant(client, asha, rao_id)

    body = (await summary(client, rao, asha_id)).json()
    assert body["last_visit_at"] is not None
    tests = {t["analyte_code"]: t for t in body["tests"]}
    assert tests["hba1c"]["since_last_visit"] is True
    assert tests["hdl"]["since_last_visit"] is False  # only in the March 2026 report before the previous visit
