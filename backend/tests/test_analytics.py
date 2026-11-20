"""Analytics slice: a test's confirmed values over time, and two reports side by side (Tech Spec §7)."""

import uuid

import pytest

from .conftest import auth, make_token
from .test_consents import grant, sign_in
from .test_extraction import make_pdf

pytestmark = pytest.mark.anyio

MARCH = make_pdf(["HbA1c 8.1 % < 7.0", "Serum Creatinine 1.1 mg/dL 0.6 - 1.1", "HDL Cholesterol 41 mg/dL > 40"])
SEPT = make_pdf(["HbA1c 7.4 % < 7.0", "Serum Creatinine 1.3 mg/dL 0.6 - 1.1", "Total Cholesterol 182 mg/dL < 200"])


async def report(client, token, data, day, confirm=True):
    r = await client.post(
        "/api/v1/documents",
        headers=auth(token),
        files={"file": ("report.pdf", data, "application/pdf")},
        data={"title": "Lab report", "doc_date": day},
    )
    assert r.status_code == 201, r.text
    doc_id = r.json()["id"]
    if confirm:
        assert (await client.post(f"/api/v1/documents/{doc_id}/confirm", headers=auth(token))).status_code == 200
    return doc_id


async def series(client, token, analyte="hba1c", **params):
    return await client.get("/api/v1/analytics/series", headers=auth(token), params={"analyte": analyte, **params})


async def compare(client, token, a, b):
    return await client.get("/api/v1/analytics/compare", headers=auth(token), params={"a": a, "b": b})


async def test_series_is_the_confirmed_values_in_date_order(client):
    asha = make_token()
    sept = await report(client, asha, SEPT, "2026-09-04")
    march = await report(client, asha, MARCH, "2026-03-12")
    await report(client, asha, make_pdf(["HbA1c 6.9 % < 7.0"]), "2026-11-01", confirm=False)  # not confirmed: left out (R3)

    r = await series(client, asha)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["analyte"] == "hba1c" and body["unit"] == "%"
    points = body["points"]
    assert [p["value_num"] for p in points] == [8.1, 7.4]
    assert [p["document_id"] for p in points] == [march, sept]
    assert points[0]["observed_at"].startswith("2026-03-12")
    assert (points[0]["ref_high"], points[0]["flag"]) == (7.0, "high")
    assert points[0]["source_page"] == 1 and len(points[0]["bbox"]) == 4

    ranged = (await series(client, asha, **{"from": "2026-06-01", "to": "2026-12-31"})).json()["points"]
    assert [p["value_num"] for p in ranged] == [7.4]
    assert (await series(client, asha, analyte="ldl")).json()["points"] == []


async def test_series_rejects_unknown_tests_and_other_patients(client):
    asha, ravi = make_token(), make_token()
    asha_id = await sign_in(client, asha)
    await report(client, asha, SEPT, "2026-09-04")
    assert (await series(client, asha, analyte="unobtainium")).status_code == 422
    assert (await series(client, ravi, patient_id=asha_id)).status_code == 404
    assert (await series(client, asha, patient_id=str(uuid.uuid4()))).status_code == 404


async def test_doctor_series_follows_consent_scope_and_is_logged(client):
    asha, rao = make_token(), make_token(role="doctor")
    asha_id, rao_id = await sign_in(client, asha), await sign_in(client, rao)
    march = await report(client, asha, MARCH, "2026-03-12")
    await report(client, asha, SEPT, "2026-09-04")

    assert (await series(client, rao, patient_id=asha_id)).status_code == 404  # no consent: patient not revealed
    assert (await series(client, rao)).status_code == 422  # a doctor must say whose series

    await grant(client, asha, rao_id, document_ids=[march])
    shared = (await series(client, rao, patient_id=asha_id)).json()["points"]
    assert [p["document_id"] for p in shared] == [march]  # only the report Asha shared

    log = (await client.get("/api/v1/access-log", headers=auth(asha))).json()["events"]
    assert log[0]["action"] == "view_series" and log[0]["actor_role"] == "doctor"


async def test_compare_gives_shared_tests_with_deltas(client):
    asha = make_token()
    march = await report(client, asha, MARCH, "2026-03-12")
    sept = await report(client, asha, SEPT, "2026-09-04")

    r = await compare(client, asha, march, sept)
    assert r.status_code == 200, r.text
    body = r.json()
    rows = {row["analyte_code"]: row for row in body["rows"]}
    assert set(rows) == {"hba1c", "creatinine"}  # HDL and total cholesterol are only in one report
    assert (rows["hba1c"]["a_value"], rows["hba1c"]["b_value"], rows["hba1c"]["delta"], rows["hba1c"]["direction"]) == (8.1, 7.4, -0.7, "down")
    assert (rows["creatinine"]["delta"], rows["creatinine"]["direction"]) == (0.2, "up")
    assert rows["creatinine"]["a_flag"] == "normal" and rows["creatinine"]["b_flag"] == "high"
    assert body["only_in_a"] == ["hdl"] and body["only_in_b"] == ["cholesterol_total"]

    log = (await client.get("/api/v1/access-log", headers=auth(asha))).json()["events"]
    assert {e["action"] for e in log[:2]} == {"compare"}


async def test_compare_needs_two_readable_reports_of_one_patient(client):
    asha, ravi, rao = make_token(), make_token(), make_token(role="doctor")
    rao_id = await sign_in(client, rao)
    march = await report(client, asha, MARCH, "2026-03-12")
    sept = await report(client, asha, SEPT, "2026-09-04")
    ravis = await report(client, ravi, SEPT, "2026-09-05")

    assert (await compare(client, ravi, march, sept)).status_code == 404
    assert (await compare(client, asha, march, march)).status_code == 422
    await grant(client, asha, rao_id, document_ids=[march])
    assert (await compare(client, rao, march, sept)).status_code == 404  # September was not shared
    await grant(client, ravi, rao_id)
    assert (await compare(client, rao, march, ravis)).status_code == 422  # two different patients


async def test_unconfirmed_reports_compare_as_empty(client):
    asha = make_token()
    march = await report(client, asha, MARCH, "2026-03-12", confirm=False)
    sept = await report(client, asha, SEPT, "2026-09-04")
    body = (await compare(client, asha, march, sept)).json()
    assert body["rows"] == [] and body["only_in_a"] == []
