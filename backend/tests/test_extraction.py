"""Extraction slice: rule-based reading of text PDFs, review, correction with history, confirmation."""

import uuid

import pytest

from app.dev import make_pdf
from app.modules import extraction

from .conftest import auth, make_token
from .test_consents import grant, sign_in
from .test_documents import PNG, upload

pytestmark = pytest.mark.anyio


REPORT = make_pdf(
    [
        "City Diagnostics, New Delhi",
        "Patient: Asha Sharma (synthetic)",
        "Test Result Unit Reference",
        "HbA1c 7.4 % < 7.0",
        "Fasting Blood Sugar 138 mg/dL 70 - 99",
        "Serum Creatinine 1.3 mg/dL 0.6 - 1.1",
        "eGFR 78 mL/min/1.73m2 > 60",
        "Total Cholesterol 182 mg/dL < 200",
        "Collected by 3 staff in 2 tubes",
    ]
)


async def extracted(client, token, doc_id):
    return await client.get(f"/api/v1/documents/{doc_id}/extraction", headers=auth(token))


async def upload_report(client, token, data=REPORT):
    r = await upload(client, token, data=data, name="report.pdf", doc_date="2026-09-04")
    assert r.status_code == 201, r.text
    return r.json()


async def test_text_pdf_values_are_read_with_source_location_and_lab_flags(client):
    asha = make_token()
    doc = await upload_report(client, asha)
    r = await extracted(client, asha, doc["id"])
    assert r.status_code == 200
    body = r.json()
    assert body["extraction_status"] == "proposed"
    got = {o["analyte_code"]: o for o in body["observations"]}
    assert set(got) == {"hba1c", "glucose_fasting", "creatinine", "egfr", "cholesterol_total"}  # the staff/tubes line is ignored

    hba1c = got["hba1c"]
    assert (hba1c["value_num"], hba1c["unit"], hba1c["ref_high"], hba1c["flag"]) == (7.4, "%", 7.0, "high")
    assert (hba1c["name"], hba1c["value_text"], hba1c["ref_text"]) == ("HbA1c", "7.4", "< 7.0")  # as printed
    assert [o["analyte_code"] for o in body["observations"]] == ["hba1c", "glucose_fasting", "creatinine", "egfr", "cholesterol_total"]
    assert got["glucose_fasting"]["ref_low"] == 70 and got["glucose_fasting"]["flag"] == "high"
    assert got["egfr"]["flag"] == "normal" and got["egfr"]["unit"] == "mL/min/1.73m2"
    assert got["cholesterol_total"]["flag"] == "normal"
    for o in body["observations"]:
        assert o["status"] == "proposed" and o["needs_review"] is False and o["confidence"] >= 0.9
        assert o["source_page"] == 1 and len(o["bbox"]) == 4
        assert o["observed_at"].startswith("2026-09-04")
        assert o["method"] == "pdf_text_rules"


async def test_implausible_value_must_be_checked_before_confirming(client):
    asha = make_token()
    doc = await upload_report(client, asha, make_pdf(["HbA1c 74 % < 7.0", "Serum Creatinine 1.3 mg/dL 0.6 - 1.1"]))
    obs = {o["analyte_code"]: o for o in (await extracted(client, asha, doc["id"])).json()["observations"]}
    assert obs["hba1c"]["needs_review"] is True and "plausible" in obs["hba1c"]["review_reason"]

    blocked = await client.post(f"/api/v1/documents/{doc['id']}/confirm", headers=auth(asha))
    assert blocked.status_code == 409

    fix = await client.patch(f"/api/v1/observations/{obs['hba1c']['id']}", headers=auth(asha), json={"value_num": 7.4, "reason": "decimal point lost"})
    assert fix.status_code == 200, fix.text
    fixed = fix.json()
    assert fixed["value_num"] == 7.4 and fixed["needs_review"] is False and fixed["user_corrected"] is True
    assert fixed["revisions"][0]["value_num"] == 74 and fixed["revisions"][0]["reason"] == "decimal point lost"

    assert fixed["value_text"] is None  # no longer what the report printed

    ok = await client.post(f"/api/v1/documents/{doc['id']}/confirm", headers=auth(asha))
    assert ok.status_code == 200
    assert all(o["status"] == "confirmed" for o in (await extracted(client, asha, doc["id"])).json()["observations"])
    # Confirmed values were sealed with their report: they can't be changed afterwards.
    late = await client.patch(f"/api/v1/observations/{obs['hba1c']['id']}", headers=auth(asha), json={"value_num": 6.0})
    assert late.status_code == 409


async def test_unexpected_unit_is_flagged_and_can_be_accepted_as_read(client):
    asha = make_token()
    doc = await upload_report(client, asha, make_pdf(["Fasting Blood Sugar 7.7 mmol/L 3.9 - 5.5"]))
    obs = (await extracted(client, asha, doc["id"])).json()["observations"][0]
    assert obs["needs_review"] is True and "unit" in obs["review_reason"]
    assert obs["unit"] == "mmol/L" and obs["expected_unit"] == "mg/dL"  # what a correction must use
    accepted = await client.patch(f"/api/v1/observations/{obs['id']}", headers=auth(asha), json={"unit": "mg/dL", "value_num": 139})
    assert accepted.status_code == 200 and accepted.json()["needs_review"] is False


async def test_scans_wait_for_manual_entry_and_can_still_be_confirmed(client):
    asha = make_token()
    doc = (await upload(client, asha, data=PNG, name="scan.png")).json()
    body = (await extracted(client, asha, doc["id"])).json()
    assert body["extraction_status"] == "manual" and body["observations"] == []
    assert (await client.post(f"/api/v1/documents/{doc['id']}/confirm", headers=auth(asha))).status_code == 200


async def test_corrections_are_validated_and_owner_only(client):
    asha, ravi = make_token(), make_token()
    doc = await upload_report(client, asha)
    obs = (await extracted(client, asha, doc["id"])).json()["observations"][0]
    path = f"/api/v1/observations/{obs['id']}"
    assert (await client.patch(path, headers=auth(asha), json={"value_num": -5})).status_code == 422
    assert (await client.patch(path, headers=auth(asha), json={"unit": "furlongs"})).status_code == 422
    assert (await client.patch(path, headers=auth(ravi), json={"value_num": 7.1})).status_code == 404
    assert (await client.patch(f"/api/v1/observations/{uuid.uuid4()}", headers=auth(asha), json={"value_num": 7.1})).status_code == 404


async def test_consented_doctor_reads_but_cannot_edit_and_reads_are_logged(client):
    asha, rao, stranger = make_token(), make_token(role="doctor"), make_token(role="doctor")
    rao_id = await sign_in(client, rao)
    doc = await upload_report(client, asha)
    assert (await extracted(client, rao, doc["id"])).status_code == 404
    await grant(client, asha, rao_id)
    seen = await extracted(client, rao, doc["id"])
    assert seen.status_code == 200
    obs_id = seen.json()["observations"][0]["id"]
    assert (await client.patch(f"/api/v1/observations/{obs_id}", headers=auth(rao), json={"value_num": 1})).status_code == 403
    assert (await extracted(client, stranger, doc["id"])).status_code == 404
    log = (await client.get("/api/v1/access-log", headers=auth(asha))).json()
    assert log["events"][0]["action"] == "view_extraction" and log["events"][0]["actor_role"] == "doctor"


def test_reference_ranges_parse_like_the_lab_prints_them():
    assert extraction.parse_range("70 - 99") == (70, 99)
    assert extraction.parse_range("0.6 – 1.1") == (0.6, 1.1)
    assert extraction.parse_range("< 7.0") == (None, 7.0)
    assert extraction.parse_range("> 60") == (60, None)
    assert extraction.parse_range("") == (None, None)


def test_flags_compare_against_the_printed_range_only():
    assert extraction.flag_for(7.4, None, 7.0) == "high"
    assert extraction.flag_for(65, 70, 99) == "low"
    assert extraction.flag_for(80, 70, 99) == "normal"
    assert extraction.flag_for(80, None, None) is None  # no range printed: no flag invented
    # A one-sided range excludes its limit; a two-sided one includes both ends.
    assert extraction.flag_for(7.0, None, 7.0) == "high"  # HbA1c 7.0 is not "< 7.0"
    assert extraction.flag_for(60, 60, None) == "low"  # eGFR 60 is not "> 60"
    assert extraction.flag_for(99, 70, 99) == "normal" and extraction.flag_for(70, 70, 99) == "normal"


async def test_expanded_panels_extract_with_loinc_ucum_and_eflm_cvs(client):
    asha = make_token()
    pdf = make_pdf(
        [
            "Comprehensive Health Check",
            "Hemoglobin 13.2 g/dL 12.0 - 15.5",
            "WBC Count 6.4 10*3/uL 4.0 - 11.0",
            "Platelet Count 240 K/uL 150 - 450",
            "ALT 28 U/L 7 - 56",
            "AST 24 IU/L 10 - 40",
            "Total Bilirubin 0.8 mg/dL 0.2 - 1.2",
            "Blood Urea Nitrogen 14 mg/dL 7 - 20",
            "Uric Acid 5.1 mg/dL 3.5 - 7.2",
            "TSH 2.4 mIU/L 0.4 - 4.2",
            "Free T4 1.1 ng/dL 0.8 - 1.8",
            "Urine ACR 18 mg/g < 30",
        ]
    )
    doc = await upload_report(client, asha, pdf)
    body = (await extracted(client, asha, doc["id"])).json()
    by_code = {o["analyte_code"]: o for o in body["observations"]}
    assert {
        "hemoglobin",
        "wbc",
        "platelets",
        "alt",
        "ast",
        "bilirubin_total",
        "bun",
        "uric_acid",
        "tsh",
        "ft4",
        "urine_acr",
    }.issubset(set(by_code))
    assert by_code["hemoglobin"]["loinc_code"] == "718-7"
    assert by_code["tsh"]["unit"] == "uIU/mL"
    assert by_code["tsh"]["ucum_unit"] == "u[IU]/mL"
    assert by_code["wbc"]["unit"] == "10^3/uL"
    assert by_code["platelets"]["ucum_unit"] == "10*3/uL"
    assert by_code["urine_acr"]["loinc_code"] == "14959-1"
    assert all(not o["needs_review"] for o in body["observations"])
