# MediChain — Core Features Plan: from demo to product

> **Date:** 28 Nov 2026 · **Based on:** `master` at `314f21e`, [CONTEXT.md](../CONTEXT.md), [PRD](./02-PRD.md), [Tech Spec](./03-Tech-Spec.md), [pros-and-cons](./pros-and-cons.md), [AI Strategy](../ai-ml/00-AI-ML-Strategy-and-Roadmap.md)
> **Status:** Proposal. Nothing here is built. Binding rules stay in [AGENTS.md](../../AGENTS.md); every slice below follows them (vertical slice, tests first, one commit, docs in the same change).

---

## 1. Why it still reads as a UI demo

The backend is real: encryption, the single policy gate, the hash-chained access log, consent, extraction with review, RCV significance and the chain registry all exist and are tested. What makes it *feel* like a demo is that **nobody real can use it**:

| Gap | Where it shows | Effect |
|:---|:---|:---|
| **No sign-in** | `frontend/src/lib/api.ts` `signIn()` calls `POST /dev/token`; there are exactly two hard-coded users in `backend/app/dev.py` | Every visitor is "Asha Sharma (demo)" |
| **The user table is a stub** | `users` has id, role, email, name, phone. `patient_profiles`, `doctor_profiles` and `institutions` are in the [Tech Spec ERD](./03-Tech-Spec.md#6-database-schema-core-entities) but not in `models.py` | No date of birth or sex (needed for reference ranges and eGFR), no doctor registration, no labs |
| **Doctors are unverified** | `role` comes only from Supabase `app_metadata`; nothing checks a medical registration | A patient can't know who they are sharing with |
| **Sharing needs a UUID** | `POST /consents` takes `grantee_id: UUID` (`modules/consents.py`) | There is no way for a patient to find their doctor |
| **One person per account** | No caregiver, family or minor model | Misses how chronic care actually works in Indian families ([pros-and-cons §3.8](./pros-and-cons.md#38-productux-gaps-p1p2)) |
| **Mock data is the default** | Frontend falls back to `data/mockData.ts` unless `NEXT_PUBLIC_API_URL` is set | The first thing anyone sees is fake |
| **The chain proves too little** | Hash registration proves "unchanged since upload", not "issued by this lab" ([pros-and-cons §3.1](./pros-and-cons.md#31-the-central-strategic-contradiction-p0)) | The headline trust feature is the weakest one |
| **No CI, no deployment** | No `.github/workflows/`, nothing hosted | No one outside this laptop can try it |

---

## 2. What everyone else already does (don't compete here)

Per the [Deep Analysis](./01-Deep-Analysis.md) and [pros-and-cons §2.2](./pros-and-cons.md#22-correct-read-on-commoditization), these are **table stakes**, offered free by ABHA-linked PHR apps and consumer health apps `[VERIFY current competitor features before pitching]`:

- upload and store reports
- an AI summary of a report
- trend charts
- a general health chatbot

MediChain needs these to be *good enough*, not better. Every hour spent polishing them is an hour not spent on the wedge.

---

## 3. The wedge: four promises no one else makes

These are already the project's thesis across the docs. This plan turns them into concrete, buildable features.

| # | Promise to the patient / doctor | Why it's hard to copy | Builds on (already exists) |
|:---:|:---|:---|:---|
| **W1** | **"This report really came from that lab."** Origin, not just integrity | Needs issuer keys, an enforced registry and lab onboarding; a PHR app can't bolt it on | `DocumentRegistry.sol`, `chain_registrations`, commitment scheme |
| **W2** | **"Is this change real, or just normal variation?"** | Needs confirmed (human-reviewed) values and per-analyte biological variation; summaries built on unreviewed OCR can't honestly say it | `observations` + review flow, `analytics.significance` (RCV) |
| **W3** | **"Your doctor gets one cited page, not a folder."** | Every number links to the source page and box; only confirmed values; deterministic first (R1, R2) | `/doctor/patients/{id}/summary`, `TrendSheet`, `SourceDialog` |
| **W4** | **"You see every time anyone opens your record."** | Tamper-evident per-patient hash chain plus on-chain anchors; most apps keep access logs private, if at all | `access_events`, `audit.chain_is_intact`, `anchorRoot()` |

Everything in §5 either makes one of these real or removes a blocker to it.

---

## 4. Foundation first: a real user database

None of W1–W4 work without real people, real doctors and real labs. This is **Phase A** and is a prerequisite, not a differentiator.

### 4.1 Schema additions

All via Alembic revisions `0007+`; `tests/test_migrations.py` must stay green.

| Table | Columns (key ones) | Why |
|:---|:---|:---|
| `patient_profiles` | `user_id` PK/FK, `date_of_birth`, `sex_at_birth`, `preferred_language` (`en`/`hi`), `abha_number` (nullable, encrypted), `tracked_conditions` (patient-chosen list, never inferred) | Age/sex are inputs to reference ranges and eGFR; language drives explanations (PA-3) |
| `doctor_profiles` | `user_id` PK/FK, `registration_number`, `council` (NMC / state council), `specialty`, `verification_status` (`pending`/`verified`/`rejected`), `verified_at`, `verified_by`, `share_code` | A patient must know who they share with; unverified doctors can't receive consent |
| `institutions` | `id`, `kind` (`lab`/`clinic`/`hospital`), `name`, `accreditation` (e.g. NABL cert no.), `signing_address` (nullable), `verified_at` | Issuer of a report (W1); same-lab comparability for RCV (W2, `same_lab` is `null` today) |
| `institution_members` | `institution_id`, `user_id`, `role` (`issuer`/`admin`) | Lab staff who may issue reports |
| `care_relationships` | `id`, `patient_id`, `caregiver_id`, `scope` (`view`/`manage`), `created_by`, `starts_at`, `revoked_at` | Family/caregiver proxy access |
| `documents.issuer_inst_id` | FK → `institutions`, nullable | Already in the Tech Spec ERD |
| `access_events.on_behalf_of` | nullable UUID | A caregiver's action is logged as theirs, for the patient |

Minors and dependants: a `patient_profiles` row whose `users` row has **no login** (guardian-managed), linked by a `care_relationships` row with `scope=manage`. DPDP Act 2023 requires verifiable parental consent for children's data `[VERIFY rules and age threshold with counsel]`.

### 4.2 Identity and roles

- **Sign-in:** Supabase Auth (already what `core/security.py` verifies). Phone OTP first, email magic link second `[ASSUMPTION: phone OTP fits Indian users best; SMS cost to check]`. `DEV_LOGIN` and `/dev/token` stay, demo only.
- **Everyone signs up as a patient.** Becoming a doctor is an application: fill `doctor_profiles` → `pending` → an admin verifies the registration number → the API sets `app_metadata.role = doctor` via the Supabase admin API and writes an audit event. The role stays sourced from the token, as today, so `security.py` doesn't change shape.
- **Verification source:** manual admin review against the National Medical Register for now `[VERIFY whether NMC exposes a lookup API]`.
- **Policy:** `policy.can_read()` gains two cases: a verified doctor with an active consent (as today, plus the `verified` check) and a caregiver with an active `care_relationships` row. No other code path reads PHI.

### 4.3 Account rights

- `GET /me/export`: the patient's documents (original bytes) and confirmed observations as a zip; FHIR bundle later (IL-4).
- `DELETE /me`: crypto-shred by destroying per-patient key material (the per-patient KEK is in the Tech Spec; today one `MASTER_KEK` wraps everything, so this needs the KEK split first). Audit rows keep ids only.

---

## 5. Feature plan

### Phase A — Real users (prerequisite)

| Slice | What | Done when |
|:---|:---|:---|
| **A0** | CI: `.github/workflows/ci.yml` running `uv run pytest` and `npm test` + `tsc` + `next build` | Every PR is checked; cheapest credibility win there is |
| **A1** | `patient_profiles` + `GET/PUT /me/profile` + onboarding step on first sign-in (name, DOB, sex, language) | Profile round-trips; consent-matrix test: no one but the patient (or a `manage` caregiver) can write it |
| **A2** | Real sign-in UI (Supabase phone OTP); `api.ts` uses the Supabase session; API mode becomes the default and mock data is kept only for the landing page | A new phone number can sign up, upload a report and see it; demo still works with `DEV_LOGIN` |
| **A3** | `doctor_profiles` + apply/verify flow + admin route (`POST /admin/doctors/{id}/verify`) | `POST /consents` refuses an unverified grantee (test); verification writes an audit event |
| **A4** | Find and invite a doctor: share by doctor's **share code / QR** or registration number; invite by phone if the doctor isn't on MediChain yet (consent sits `pending` until they sign up and are verified) | A patient shares without ever seeing a UUID; this is the growth loop the critique says is missing |
| **A5** | Caregivers and dependants: `care_relationships`, invite a family member, guardian-managed profiles, `on_behalf_of` in the audit chain | A caregiver can upload and review for a parent; the parent's access log shows "Rahul, on your behalf" |

### Phase B — The wedge

| Slice | Promise | What | Done when |
|:---|:---|:---|:---|
| **B1** | W1 | `institutions` + `documents.issuer_inst_id`; patient picks or confirms the lab on upload; analytics fills `same_lab` | Compare/significance say whether two values came from the same lab |
| **B2** | W1 | **Lab-signed issuance:** contract `registerSigned(commitment, issuedAt, sig)` with EIP-712 and an enforced issuer allowlist (pros-and-cons §3.5 #4); `POST /issuer/documents` for lab members, delivered to the patient by phone/ABHA | A report issued by the synthetic "MediChain Demo Lab" verifies as *issued by*; an uploaded copy of the same file is matched to it |
| **B3** | W1 | **Trust ladder in the UI** (AI Plan 05 §2): *Issued by lab (signature verified)* › *Unchanged since you added it* › *Signs of editing found* (TS-1 PDF structural forensics as the interim signal for unsigned uploads). Plain words on the main canvas; hashes stay in the receipt drawer | Each state has icon + text; copy never claims origin without a signature |
| **B4** | W2 | **Significance as the headline of every trend:** "Up 0.4 — within normal day-to-day variation" vs "larger than normal variation" on the patient and doctor views; replace demo CVs with sourced biological-variation CVs `[VERIFY: EFLM database]`; personal baseline once ≥ 3 confirmed values | Every change shown anywhere carries its significance line; tests cover each analyte's CV source |
| **B5** | W3 | **Pre-consult brief as the doctor's landing page:** one page, "since last visit" (from the previous consent window), significance lines, every number opens its source page/box, print/PDF | A doctor reaches the brief in one click from the patient list; no number on it lacks a source (test) |
| **B6** | W4 | **Access receipts the patient actually sees:** a notification on each doctor/caregiver read (email first, SMS later), daily Merkle root of each patient's chain anchored via `anchorRoot()`, rule-based flags (bulk reads, reads after consent expiry attempts, off-hours) per TS-3 | Patient gets "Dr. Rao opened 2 reports at 10:14"; a tampered log row is caught against the anchored root (test) |
| **B7** | W3 + W4 | **Share at the clinic desk:** doctor shows a QR; patient scans, picks reports (or "last 6 months"), picks a duration; consent is purpose-bound and auto-expires | Two taps from scan to shared; expiry and revoke are covered by the consent-matrix tests |

### Phase C — Make the data real enough to trust

| Slice | What | Note |
|:---|:---|:---|
| **C1** | Model gateway + `model_runs` table (R4, R5) | Required before any model touches a report |
| **C2** | OCR path for scans and photos (DI plan 01), through the gateway, synthetic data only until the §8.1 gates | Today scans fall to `manual`; `[ASSUMPTION]` many Indian reports arrive as phone photos |
| **C3** | Extraction catalogue from 9 analytes to the common chronic-care panels (CBC, LFT, KFT, thyroid, lipid, HbA1c, urine ACR) with LOINC/UCUM mapping (DI-7) | Keeps W2 and W3 useful beyond diabetes |
| **C4** | Hindi explanations of confirmed values, terminology-locked (PA-3) | Only phrasing; numbers from code (R1) |
| **C5** | Staging deployment (Supabase Postgres + Storage, hosted API, hosted frontend, Polygon Amoy) with synthetic data | First time anyone else can use it |

---

## 6. Deliberately not building

Commodity or unsafe; saying no keeps the wedge sharp.

- A free-form health chatbot (the rules-only assistant stays; the LLM version waits for C1 and a gold set).
- Diagnosis, dosing, drug-interaction advice, or patient-facing risk prediction (AGENTS.md "Never build").
- Appointment booking, medicine delivery, video consults, fitness tracking.
- Putting any identity, consent or PHI on chain.

---

## 7. Order and rough size

```
A0 ─ A1 ─ A2 ─ A3 ─ A4 ─┬─ B5 ─ B7          (doctor value)
                        ├─ B4               (significance; needs only confirmed data)
                        ├─ B6               (access receipts)
                        └─ A5               (caregivers)
B1 ─ B2 ─ B3                                 (origin; B2 needs a design-partner lab to be more than simulated)
C1 ─ C2 ─ C3 ─ C4 ; C5 any time after A2
```

`[ASSUMPTION]` sizes at the current one-slice-per-commit pace: Phase A ≈ 6 slices, Phase B ≈ 7, Phase C ≈ 5. **A0–A4 plus B4, B5 and B6** is the smallest set that turns the demo into something a real patient and a real doctor can use, and that already does three things the commodity apps don't.

---

## 8. Decisions needed before Phase A

| # | Decision | Default if no answer |
|:---:|:---|:---|
| 1 | Phone OTP, email, or both at launch? | Phone OTP + email fallback |
| 2 | Who verifies doctors: a manual admin queue, or an automated registry lookup? | Manual admin queue |
| 3 | Is there a design-partner lab for B2? | Simulated "MediChain Demo Lab" with a test key, labelled as such |
| 4 | Do caregivers (A5) come before or after the doctor features (B5–B7)? | After |
| 5 | Keep mock-data mode at all once A2 lands? | Landing page only |
