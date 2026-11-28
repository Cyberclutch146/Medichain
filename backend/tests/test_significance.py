"""Significance slice (AI Plan 02 LB-1): is a change bigger than normal day-to-day variation?"""

import uuid

import pytest

from app.modules import analytics
from app.modules.extraction import BY_CODE

from .conftest import auth, make_token
from .test_analytics import MARCH, SEPT, report
from .test_consents import grant, sign_in
from .test_extraction import make_pdf

pytestmark = pytest.mark.anyio


async def significance(client, token, analyte="hba1c", **params):
    return await client.get("/api/v1/analytics/significance", headers=auth(token), params={"analyte": analyte, **params})


def test_symmetric_rcv_matches_the_worked_example():
    # AI Plan 02: HbA1c 8.0 → 7.4 with CV_A 2.0 %, CV_I 1.5 % → RCV ≈ 6.9 %, change −7.5 % exceeds it.
    r = analytics.rcv(cv_a=2.0, cv_i=1.5)
    assert r["method"] == "symmetric" and round(r["up"], 1) == 6.9 and round(r["down"], 1) == -6.9
    assert analytics.verdict(-7.5, r) == "exceeds_rcv_down"
    assert analytics.verdict(-6.0, r) == "within_rcv"
    assert analytics.verdict(7.0, r) == "exceeds_rcv_up"


def test_log_normal_rcv_is_used_for_highly_variable_tests():
    r = analytics.rcv(cv_a=3.0, cv_i=20.0)
    assert r["method"] == "log_normal"
    assert round(r["up"], 1) == 74.2 and round(r["down"], 1) == -42.6  # asymmetric: rises need more than falls


async def test_last_two_results_by_default_with_patient_wording(client):
    asha = make_token()
    march = await report(client, asha, MARCH, "2026-03-12")
    sept = await report(client, asha, SEPT, "2026-09-04")

    r = await significance(client, asha)
    assert r.status_code == 200, r.text
    body = r.json()
    assert (body["from"]["value"], body["to"]["value"]) == (8.1, 7.4)
    assert (body["from"]["document_id"], body["to"]["document_id"]) == (march, sept)
    assert body["pct_change"] == -8.6 and body["verdict"] == "exceeds_rcv_down"
    assert body["rcv"]["z"] == 1.96 and "EFLM" in body["rcv"]["cv_i_source"]
    assert body["personal_baseline"] is None  # < 3 confirmed values
    assert body["comparability"] == {"same_unit": True, "same_lab": None}  # lab identity is not stored yet
    assert body["text"] == "This change is bigger than normal day-to-day variation."
    for word in ("better", "worse", "improv"):
        assert word not in body["text"].lower()


async def test_small_change_is_within_variation_and_doctor_gets_clinician_wording(client):
    asha, rao = make_token(), make_token(role="doctor")
    asha_id, rao_id = await sign_in(client, asha), await sign_in(client, rao)
    await report(client, asha, SEPT, "2026-09-04")
    await report(client, asha, make_pdf(["HbA1c 7.3 % < 7.0"]), "2026-11-01")
    await grant(client, asha, rao_id)

    mine = (await significance(client, asha)).json()
    assert mine["verdict"] == "within_rcv" and mine["text"] == "This change is within normal day-to-day variation."
    theirs = await significance(client, rao, patient_id=asha_id)
    assert theirs.status_code == 200
    assert theirs.json()["text"].startswith("Δ -1.4% within RCV (±")
    log = (await client.get("/api/v1/access-log", headers=auth(asha))).json()["events"]
    assert log[0]["action"] == "view_significance" and log[0]["actor_role"] == "doctor"


async def test_chosen_observations_and_refusals(client):
    asha, ravi = make_token(), make_token()
    asha_id = await sign_in(client, asha)
    march = await report(client, asha, MARCH, "2026-03-12")
    sept = await report(client, asha, SEPT, "2026-09-04")
    ext = lambda d: client.get(f"/api/v1/documents/{d}/extraction", headers=auth(asha))  # noqa: E731
    obs = {d: {o["analyte_code"]: o["id"] for o in (await ext(d)).json()["observations"]} for d in (march, sept)}

    picked = await significance(client, asha, analyte="creatinine", a=obs[march]["creatinine"], b=obs[sept]["creatinine"])
    assert picked.status_code == 200 and picked.json()["pct_change"] == 18.2

    assert (await significance(client, asha, analyte="hdl")).status_code == 422  # only one result
    assert (await significance(client, asha, analyte="glucose_pp")).status_code == 422  # no variation data
    assert (await significance(client, asha, a=obs[march]["hba1c"], b=obs[sept]["creatinine"])).status_code == 422  # mixed tests
    assert (await significance(client, asha, a=obs[march]["hba1c"])).status_code == 422  # one of two
    assert (await significance(client, ravi, a=obs[march]["hba1c"], b=obs[sept]["hba1c"])).status_code == 404
    assert (await significance(client, ravi, patient_id=asha_id)).status_code == 404
    assert (await significance(client, asha, a=str(uuid.uuid4()), b=obs[sept]["hba1c"])).status_code == 404


def test_every_test_with_variation_data_has_a_source():
    for analyte in BY_CODE.values():
        assert (analyte.cv_i is None) == (analyte.cv_a is None)
        if analyte.cv_i is not None:
            assert analyte.cv_i_source and "EFLM" in analyte.cv_i_source
            assert analyte.cv_a_source


async def test_personal_baseline_activates_with_three_confirmed_values(client):
    asha = make_token()
    await report(client, asha, MARCH, "2026-03-12")
    await report(client, asha, SEPT, "2026-09-04")
    # 2 values -> no personal baseline yet.
    s2 = (await client.get("/api/v1/analytics/series", params={"analyte": "hba1c"}, headers=auth(asha))).json()
    assert s2["personal_baseline"] is None

    # 3rd confirmed value -> personal baseline computed.
    await report(client, asha, make_pdf(["HbA1c 7.3 % < 7.0"]), "2026-11-01")
    s3 = (await client.get("/api/v1/analytics/series", params={"analyte": "hba1c"}, headers=auth(asha))).json()
    pb = s3["personal_baseline"]
    assert pb is not None and pb["count"] == 3 and pb["median"] == 7.4
    sig3 = (await significance(client, asha)).json()
    assert sig3["personal_baseline"]["count"] == 3
