"""Lab identity and same_lab comparability tests (B1)."""

import pytest

from .conftest import auth, make_token
from .test_analytics import MARCH, SEPT
from .test_consents import grant, sign_in
from .test_documents import PDF, upload

pytestmark = pytest.mark.anyio


async def upload_from_lab(client, token, pdf, day, *, issuer_name=None, issuer_inst_id=None):
    data = {"title": f"Panel {day}", "doc_date": day}
    if issuer_name:
        data["issuer_name"] = issuer_name
    if issuer_inst_id:
        data["issuer_inst_id"] = issuer_inst_id
    r = await client.post(
        "/api/v1/documents",
        headers=auth(token),
        files={"file": (f"{day}.pdf", pdf, "application/pdf")},
        data=data,
    )
    assert r.status_code == 201, r.text
    doc_id = r.json()["id"]
    assert (await client.post(f"/api/v1/documents/{doc_id}/confirm", headers=auth(token))).status_code == 200
    return r.json()


async def test_lab_identity_on_upload_and_same_lab_comparability(client):
    asha, rao, admin = make_token(), make_token(role="doctor"), make_token(role="admin")
    await sign_in(client, asha)
    rao_id = await sign_in(client, rao)
    await sign_in(client, admin)

    # Admin registers a verified lab; patient can list it.
    lab_a = (
        await client.post(
            "/api/v1/institutions",
            headers=auth(admin),
            json={"kind": "lab", "name": "City Diagnostics", "accreditation": "NABL-101"},
        )
    ).json()
    listed = (await client.get("/api/v1/institutions", params={"kind": "lab"}, headers=auth(asha))).json()
    assert any(i["id"] == lab_a["id"] and i["name"] == "City Diagnostics" for i in listed)

    d1 = await upload_from_lab(client, asha, MARCH, "2026-03-12", issuer_inst_id=lab_a["id"])
    # Uploading with the same lab name matches the same institution.
    d2 = await upload_from_lab(client, asha, SEPT, "2026-09-04", issuer_name="City Diagnostics")
    assert d1["issuer_inst_id"] == d2["issuer_inst_id"] == lab_a["id"]
    assert d2["issuer_name"] == "City Diagnostics"

    # Compare & significance report same_lab: True.
    cmp_same = (await client.get("/api/v1/analytics/compare", params={"a": d1["id"], "b": d2["id"]}, headers=auth(asha))).json()
    assert cmp_same["same_lab"] is True
    sig_same = (await client.get("/api/v1/analytics/significance", params={"analyte": "hba1c"}, headers=auth(asha))).json()
    assert sig_same["comparability"]["same_lab"] is True

    # A report from a different lab produces same_lab: False.
    d3 = await upload_from_lab(client, asha, SEPT, "2026-10-01", issuer_name="Metro PathLab")
    assert d3["issuer_inst_id"] != lab_a["id"]
    cmp_diff = (await client.get("/api/v1/analytics/compare", params={"a": d1["id"], "b": d3["id"]}, headers=auth(asha))).json()
    assert cmp_diff["same_lab"] is False
    sig_diff = (await client.get("/api/v1/analytics/significance", params={"analyte": "hba1c"}, headers=auth(asha))).json()
    assert sig_diff["comparability"]["same_lab"] is False

    # A report without a lab produces same_lab: None, and can be confirmed later via PATCH /issuer.
    d4 = (await upload(client, asha, data=PDF, doc_date="2026-11-01")).json()
    assert d4["issuer_inst_id"] is None and d4["issuer_name"] is None
    cmp_unknown = (await client.get("/api/v1/analytics/compare", params={"a": d1["id"], "b": d4["id"]}, headers=auth(asha))).json()
    assert cmp_unknown["same_lab"] is None

    patched = (
        await client.patch(f"/api/v1/documents/{d4['id']}/issuer", headers=auth(asha), json={"issuer_inst_id": lab_a["id"]})
    ).json()
    assert patched["issuer_name"] == "City Diagnostics"

    # Doctor also sees issuer_name on shared reports.
    asha_id = (await client.get("/api/v1/me", headers=auth(asha))).json()["id"]
    await grant(client, asha, rao_id)
    doc_list = await client.get(f"/api/v1/doctor/patients/{asha_id}/documents", headers=auth(rao))
    assert doc_list.status_code == 200
    assert any(d["issuer_name"] == "City Diagnostics" for d in doc_list.json())
