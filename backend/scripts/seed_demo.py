"""Fill a local API with the demo walkthrough: Asha (patient) with four synthetic lab reports,
three confirmed and registered on chain, one waiting for review, and Dr. Rao with 30-day access.

    uv run uvicorn app.main:app --port 8000      # with DEV_LOGIN=true in .env
    uv run python scripts/seed_demo.py           # once; running it again changes nothing

It goes through the API like the frontend will, so upload, extraction, consent and chain
registration all run for real. All data is synthetic.
"""

import asyncio
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.dev import DEMO, make_pdf  # noqa: E402

LAB, PATIENT = "City Diagnostics, New Delhi (synthetic)", f"Patient: {DEMO['patient'].name}"
REPORTS = [
    ("Diabetes panel, March", "2026-03-12", True, [
        "HbA1c 8.1 % < 7.0", "Fasting Blood Sugar 152 mg/dL 70 - 99", "Serum Creatinine 1.1 mg/dL 0.6 - 1.1",
        "eGFR 84 mL/min/1.73m2 > 60", "Total Cholesterol 205 mg/dL < 200", "LDL Cholesterol 128 mg/dL < 100",
        "HDL Cholesterol 41 mg/dL > 40", "Triglycerides 190 mg/dL < 150",
    ]),
    ("Diabetes panel, June", "2026-06-20", True, [
        "HbA1c 7.8 % < 7.0", "Fasting Blood Sugar 141 mg/dL 70 - 99", "Serum Creatinine 1.2 mg/dL 0.6 - 1.1",
        "eGFR 80 mL/min/1.73m2 > 60",
    ]),
    ("Diabetes panel, September", "2026-09-04", True, [
        "HbA1c 7.4 % < 7.0", "Fasting Blood Sugar 138 mg/dL 70 - 99", "Serum Creatinine 1.3 mg/dL 0.6 - 1.1",
        "eGFR 78 mL/min/1.73m2 > 60", "Total Cholesterol 182 mg/dL < 200", "LDL Cholesterol 104 mg/dL < 100",
        "HDL Cholesterol 44 mg/dL > 40", "Triglycerides 160 mg/dL < 150",
    ]),
    # Left unconfirmed: "71" is a lost decimal point (7.1), so the review step has something to show.
    ("Follow-up, November", "2026-11-10", False, ["HbA1c 71 % < 7.0", "Fasting Blood Sugar 129 mg/dL 70 - 99"]),
]  # fmt: skip


async def seed(client: httpx.AsyncClient) -> dict:
    async def sign_in(who: str) -> dict:
        r = await client.post("/api/v1/dev/token", json={"as": who})
        r.raise_for_status()
        headers = {"Authorization": f"Bearer {r.json()['access_token']}"}
        (await client.patch("/api/v1/me", headers=headers, json={"full_name": DEMO[who].name})).raise_for_status()
        return headers

    patient, doctor = await sign_in("patient"), await sign_in("doctor")
    if (await client.get("/api/v1/documents", headers=patient)).json():
        return {"created": False}

    statuses = []
    for title, day, confirm, lines in REPORTS:
        pdf = make_pdf([LAB, PATIENT, "Test Result Unit Reference", *lines])
        r = await client.post(
            "/api/v1/documents",
            headers=patient,
            files={"file": (f"{day}.pdf", pdf, "application/pdf")},
            data={"title": title, "doc_date": day, "issuer_name": LAB},
        )
        r.raise_for_status()
        status = r.json()["status"]
        if confirm:
            c = await client.post(f"/api/v1/documents/{r.json()['id']}/confirm", headers=patient)
            c.raise_for_status()
            status = c.json()["status"]
        statuses.append((title, status))

    expires = (datetime.now(UTC) + timedelta(days=30)).isoformat()
    (await client.post("/api/v1/consents", headers=patient, json={"grantee_id": str(DEMO["doctor"].id), "expires_at": expires})).raise_for_status()
    return {"created": True, "reports": statuses}


async def main(api: str) -> None:
    async with httpx.AsyncClient(base_url=api, timeout=60) as client:
        try:
            result = await seed(client)
        except httpx.ConnectError:
            sys.exit(f"No API at {api}. Start it first: uv run uvicorn app.main:app --port 8000")
        except httpx.HTTPStatusError as e:
            hint = " Is DEV_LOGIN=true set in .env?" if e.response.status_code == 404 else ""
            sys.exit(f"{e.request.method} {e.request.url.path} failed with {e.response.status_code}.{hint}")
    if not result["created"]:
        print("Already seeded; nothing changed. Delete medichain-dev.db and the storage folder to start over.")
        return
    for title, status in result["reports"]:
        print(f"  {title}: {status}")
    print(f"Seeded {DEMO['patient'].name} and {DEMO['doctor'].name} (30-day access to every report).")
    print('Sign in with POST /api/v1/dev/token {"as": "patient"} or {"as": "doctor"}.')


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000"))
