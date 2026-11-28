# MediChain: product, rules and plan

> **As of 28 Nov 2026.** Why MediChain exists, the rules every feature follows, and everything left to build, in order.
> What exists today: [STATUS.md](./STATUS.md) (plain English) and [TECHNICAL.md](./TECHNICAL.md) (as built). Binding rules for code: [AGENTS.md](../AGENTS.md).
> **Tags:** `[VERIFY]` means check against a primary source before relying on it; `[ASSUMPTION]` means a planning guess.

---

## 1. The problem and the people

Lab reports in India are scattered across paper, phone photos, WhatsApp and lab portals. That causes three problems:

1. **Patients can't see their trend.** Is this HbA1c better or worse than last spring?
2. **Doctors get a pile, not a picture.** They flick through printouts in an 8-minute consult.
3. **Sharing is all or nothing and invisible.** Patients can't limit it, take it back, or see who looked. And nothing proves a PDF wasn't edited.

| Persona | Who | Needs |
|:---|:---|:---|
| **Asha** (patient) | 44, Type-2 diabetes, reports from 3 labs over 6 years, Android, Hindi and English | See her trend; understand new reports; share selectively; know who looked |
| **Dr. Rao** (GP or endocrinologist) | Private clinic, about 40 patients a day | A one-page summary with changes; confidence a report is genuine |
| **City Diagnostics** (lab) | Mid-size lab exporting PDFs from its lab system | Issue reports that can be verified; fewer "is this real?" calls |
| **Admin** (platform) | Trust, safety and support | Verify doctors and labs; review suspicious access |

**Vision:** every person in India can carry a complete, verifiable medical history, understand it, and decide precisely who sees it.

---

## 2. Positioning: compete only where others don't

**Already free and commoditised.** These are offered by ABDM-linked apps such as Aarogya Setu 2.0 (launched 29 Jun 2026, with Gemma 4 lab digitisation and FHIR output) and Eka Care `[VERIFY before pitching]`:
- upload and storage
- an AI summary of a report
- trend charts
- a general chatbot

MediChain needs these to be good enough, not better. It positions itself as the **trust and clinician-synthesis layer on top of ABDM**, not a competitor. It plans ABHA sign-in (milestone M1) and consent-based record fetch (M3, where MediChain acts as a Health Information User, or HIU) for later.

**The wedge: four promises nobody else makes**

| # | Promise | Builds on (already exists) |
|:---:|:---|:---|
| **W1** | "This report really came from that lab": proof of **origin**, not just integrity | Registry contract, commitments |
| **W2** | "Is this change real, or normal variation?" | Human-confirmed values, the RCV calculation |
| **W3** | "Your doctor gets one cited page, not a folder" | Doctor summary with source links |
| **W4** | "You see every time anyone opens your record" | Hash-chained log; root anchoring in the contract |

**The honest view of blockchain** (from the original blueprint's analysis):
- **What it gives:** a hash on a public chain gives tamper evidence and an independent timestamp, a real but modest value.
- **What it doesn't:** it does **not** prove origin. Only an issuer's signature does.
- **Not on chain:** on-chain permissions are theatre (the server holds the keys anyway), and putting health data on chain is forbidden.
- **What goes on chain:** only salted commitments, Merkle roots and issuer addresses.

Salting makes erasure workable: delete the file and the salt, and the commitment becomes meaningless.

**Business model candidates:**

| Model | Fit |
|:---|:---|
| Free patient app plus a paid clinic subscription | **Strong**: proven in India |
| Lab subscription: pre-issuance checks, signed issuance, ABDM-ready output | **Promising**: needs a pilot lab |
| Verification API for insurers | Later |
| Patient premium | Weak alone |

**Kill or pivot criteria:**
- If patients say Aarogya Setu or Eka already meet their needs → pivot to B2B signed-report issuance.
- If no lab will pilot signing within 3 months → drop the blockchain and use plain digital signatures with RFC 3161 timestamps.
- If extraction accuracy on phone photos stays below 85% → support digital PDFs only.

---

## 3. Non-goals (never build)

- Diagnosis, dosing advice, drug-interaction advice, or patient-facing risk prediction or forecasting.
- Health data, identities, ciphertext or consent logic on any blockchain.
- Unconfirmed values in analytics.
- Real patient data before the gates in §5.5 pass. Until then, synthetic data only.
- Training models on patient data without a separate, revocable opt-in.
- Appointment booking, medicine delivery, video consults, a free-form health chatbot.
- NFTs or tokens, or paying patients for data.
- Storing reports on IPFS or any permanent shared storage.

---

## 4. Rules every feature follows

### 4.1 AI rules R1–R10 (binding; mirrored in AGENTS.md)

| Rule | In one line |
|:---|:---|
| R1 | Numbers come from deterministic code; models only phrase facts they are given |
| R2 | Every generated claim cites an observation or `(document, page, bbox)`, and citations are verified before display |
| R3 | Nothing enters analytics without human confirmation when confidence is low or a rule fires |
| R4 | PHI routing is enforced in code: every model call carries a `data_class` (`synthetic`, `deidentified` or `phi`), and the gateway refuses `phi` to unapproved providers |
| R5 | Every model call writes a `model_runs` row (model, version, prompt hash, parameters) |
| R6 | Assistants use typed, policy-checked tools, never free-form SQL |
| R7 | Forensic and anomaly outputs are signals with evidence, never verdicts ("Edited before upload?", never "fake") |
| R8 | No AI feature ships without a gold set, a metric and a CI threshold |
| R9 | Clinician-only outputs stay clinician-only until a clinical advisor signs off |
| R10 | On model failure, fall back to deterministic output or hide the feature |

### 4.2 Regulatory risk tiers

The tier is set by **what the user sees and how it is worded**, not by the algorithm.

| Tier | Meaning | Examples | Gate before real users |
|:---:|:---|:---|:---|
| T0 | Operational, with no medical purpose | De-identification, anomaly detection, capture quality | Evaluation and security review |
| T1 | Restates the patient's own verified data | Summaries, translation, charts | Evaluation and clinical-advisor content review |
| T2 | Derives clinical quantities for clinicians | RCV, eGFR, the pre-consult brief | Clinical sign-off, a written CDSCO Medical Device Software (MDSW) classification opinion `[VERIFY]`, BODH-style validation |
| T3 | Predictive or diagnostic | Forecasting, risk scores, interaction advice | **Out of scope** |

### 4.3 Product and UI rules

These are condensed; the full rules are in [DESIGN.md](../DESIGN.md).

- **Calm and quiet:**
  - one primary action per screen;
  - no card-in-card, KPI walls, gradient text, glass, sparkle "AI" icons or tracked uppercase eyebrows (the emergency card header is the one exception);
  - fewer than 80 words on screen.
- **Plain words:**
  - no developer plumbing on the patient's main canvas: hashes and transactions live in the receipt drawer;
  - no evaluative health words for patients (*better, worse, improving, risk*);
  - confidence in words, never percentages.
- **Honest:**
  - no "Verified" without an issuer signature;
  - no fake progress timers;
  - motion only for real events.
- **Accessible:** WCAG 2.2 AA; icon plus text for every state; text never below 13 px; touch targets at least 44 px; keyboard paths; a reduced-motion alternative for everything.
- **AI surfaces:** a provenance line ("Written from 3 verified reports · Generated · About this"); a citation chip on every sentence; text shown only after verification; every refusal offers a next step.

**Trust ladder.** It replaces the single "Verified" badge.

| Level | Label | Condition |
|:---:|:---|:---|
| 4 | Verified from ‹lab› | Issuer signature valid and anchored |
| 3 | Unchanged since you added it | Anchored, no signature, no forensic cautions |
| 2 | Unchanged since you added it · Edited before upload? | Anchored, with forensic cautions |
| 1 | Being sealed | Not anchored yet |
| 0 | Doesn't match the sealed copy | Mismatch |

---

## 5. Everything left to build, in order

The order follows [STATUS.md §4](./STATUS.md#4-suggested-order-of-work).

**How every slice is built** (from AGENTS.md):
- one vertical slice per commit, tests first;
- every read goes through `policy.py` and writes an audit row;
- docs are updated in the same change.

### 5.1 Phase A: real users (prerequisite for everything else)

| Slice | What | Done when |
|:---|:---|:---|
| A0 | Add the frontend (`npm test`, `tsc`, `next build`) to CI | Every pull request is checked |
| A1 | `patient_profiles` (date of birth, sex, language, ABHA number encrypted and optional), `GET`/`PUT /me/profile`, and onboarding on first sign-in | Only the patient, or a "manage" caregiver, can write it |
| A2 | Real sign-in (Supabase phone code first, then email). The API becomes the default; mock data stays only on the landing page | A new phone number can sign up and upload; `DEV_LOGIN` still works for the demo |
| A3 | `doctor_profiles` with registration number and council: apply → pending → an admin verifies → the role is set in Supabase `app_metadata` | Consent to an unverified doctor is refused; verification is audited |
| A4 | Share by the doctor's share code, QR or registration number; invite by phone (consent stays pending until the doctor is verified) | A patient never sees a UUID |
| A5 | Caregivers and dependants: `care_relationships` (view or manage), guardian-managed profiles, `on_behalf_of` in the log | The log reads "Rahul, on your behalf"; children's data needs verifiable parental consent `[VERIFY with counsel]` |

**Account rights:**
- `GET /me/export`: the patient's files and values.
- `DELETE /me`: crypto-shred. It first needs per-patient keys, because today one `MASTER_KEK` wraps everything.

### 5.2 Blockchain plan, phases 3–6

Phases 1–2 are built: contract v2, the Hardhat project, the RPC-budgeted client, and the local node in `med`.

**Phase 3: no chain reads on page loads; "check it yourself"; sessions; one record request**
- **Backend:**
  - `GET /verification` reads only the database and logs `view_receipt` instead of `verify`.
  - A server session cache keyed by token hash, expiring at 60 s or the token's `exp`, whichever is sooner; `PATCH /me` evicts it.
  - A new `GET /record`: documents, values and anchor status in 3 queries, replacing 2N + 5 HTTP calls.
  - Database settings: `pool_pre_ping`, `statement_cache_size=0` for the Supabase transaction pooler `[VERIFY]`, and an index on `access_events (patient_id, id)`.
- **Frontend:**
  - Keep the demo token in `sessionStorage`; fetch the receipt only when the drawer opens.
  - `components/seal/` (move `SealState` there and add `VerificationSequence`) plus `lib/verify.ts`.
  - "Check this report": download the original → hash it with `sha256Hex` (the ring follows real progress) → recompute the commitment with viem's `keccak256` → read `verify(commitment)` directly from the chain at `NEXT_PUBLIC_CHAIN_RPC_URL`.
  - Results: match, mismatch, being sealed, or "couldn't reach the public record" (never shown as a mismatch). Each result is cached in the browser for 10 minutes.
- **Targets:** a dashboard load makes **0** RPC calls and **5** HTTP requests. The server makes no chain reads for users.

**Phase 4: Merkle library.** `app/core/merkle.py`, using the encoding in [TECHNICAL.md §7.3](./TECHNICAL.md#73-merkle-encoding-v1-frozen-once-batching-ships).
- Tests cover every size from 1 to 33 leaves, every proof, tampering, a node posing as a leaf, duplicates and ordering.
- The Python results must equal the contract's `verifyInclusion`.
- Then freeze `merkle-vectors.json` as v1.

**Phase 5: outbox, batches and the background worker** (the largest slice; it may split into schema plus worker)
- **Migration `0007`:**
  - `anchor_batches` (root, `built → signed → submitted → anchored`, nonce, `tx_hash` and `raw_tx` stored **before** broadcast, block, block time, attempts, error code);
  - `anchor_leaves` (a unique leaf, batch id, stored proof);
  - document status becomes `uploaded → confirmed → registered`;
  - `anchor_status` (`queued`, `submitted`, `anchored`, `delayed` or `legacy`) in API responses.
- **Confirm** writes the leaf in the same transaction and makes **no chain call**.
- **Worker:**
  1. A single leader (`pg_try_advisory_lock`) sends transactions.
  2. Reconcile: adopt a root already on chain, or re-broadcast the same raw transaction.
  3. Build a batch at 256 leaves, or when the oldest leaf is older than 600 s on Amoy or 2 s locally.
  4. Sign, then broadcast.
  5. Mark the batch anchored after `CHAIN_CONFIRMATIONS` blocks.
  6. Back off for `min(15 s × 2^n, 30 min)`. An `AlreadyAnchored` revert means the root already landed.
- **Frontend:** poll `GET /documents` every 3 s, doubling to 30 s, only while something is in flight.
- **Done when:** a confirmed report can never be lost or shown sealed early; crash injection at each state still ends with exactly one anchored root.

**Phase 6: proof receipts**
- `GET /verification` adds the root, proof, batch transaction and block.
- `frontend/src/lib/merkle.ts` checks the proof in the browser, then reads `roots(root)` once.
- The Seal shows three results: the file matches its fingerprint; it is included in batch #n; the batch root is on the public record.
- An offline Python checker verifies a receipt from its JSON and the file alone.

**Before going to Amoy, verify these `[VERIFY]` items:**
- Polygon's finality depth (which sets `CHAIN_CONFIRMATIONS`);
- Amoy's minimum tip (the code assumes 30 gwei);
- whether providers count batched JSON-RPC calls separately;
- CORS support on public Amoy RPCs, for browser reads;
- the Supabase pooler setting.

Retire any old deployment whose relayer is also its owner.

**Later, on the same batch machinery, in this order:**
1. Audit-log anchoring: a daily blinded head of each patient's log (leaf kind `0x02`).
2. A public `/verify` page with a QR code, reusing the Seal; the doctor's report view gets the Seal too.
3. Publishing proofs (never files) to IPFS.
4. EIP-712 lab signatures (`registerSigned`) with an issuer status list.
5. Consent receipts (leaf kind `0x03`).

### 5.3 Phase B: the wedge

| Slice | Promise | What |
|:---|:---|:---|
| B1 | W1 | `institutions` and `documents.issuer_inst_id`; the patient confirms the lab on upload; analytics fills `same_lab` |
| B2 | W1 | Lab-signed issuance: `registerSigned(commitment, issuedAt, sig)` (EIP-712) with an enforced issuer allowlist, and `POST /issuer/documents` for lab members. Needs a partner lab; until then, a clearly labelled "MediChain Demo Lab" |
| B3 | W1 | The trust ladder in the UI (§4.3), with PDF forensic signals (§5.5, TS-1) as the interim evidence for unsigned uploads |
| B4 | W2 | A significance line on every trend, for patient and doctor: "within / bigger than normal day-to-day variation". Replace the demo figures with sourced ones (EFLM database `[VERIFY]`); add a personal baseline once there are 3 or more values |
| B5 | W3 | The pre-consult brief as the doctor's landing page: "since last visit", significance lines, every number linked to its source, printable on one page |
| B6 | W4 | Access receipts: a notification on each doctor or caregiver read (email first), a daily anchored root of each patient's log, and rule-based flags (bulk reads, off-hours, reads attempted after expiry) |
| B7 | W3, W4 | Share at the clinic desk: the doctor shows a QR; the patient picks reports and a duration; the consent is purpose-bound and expires automatically |

**Smallest set that turns the demo into a product:** A0–A4 plus B4, B5 and B6.

### 5.4 Production readiness and compliance

**Infrastructure:**
- hosting in an Indian region: Supabase Postgres and Storage, a hosted API and frontend;
- `MASTER_KEK` in a KMS, with per-patient keys and rotation;
- encrypted backups with a quarterly restore drill;
- rate limits (60 requests a minute per user; 10 for auth and AI);
- `Idempotency-Key` on uploads;
- monitoring and alerts; SLOs; load tests;
- a sandboxed PDF parser with page and size limits and malware scanning;
- reliable background jobs (Arq and Redis, with a reconciler);
- document versioning and supersession, for re-issued reports.

**Authentication:** MFA for doctors and admins; JWT issuer, audience and expiry tests; and a decision on the RLS model. The API currently connects with full rights, so database row-level security would add nothing.

**DPDP (India's data law).** Rules were notified 13 Nov 2025; Consent Manager provisions began 13 Nov 2026; core obligations start 13 May 2027.
- purpose-specific consent notices;
- data export and deletion (crypto-shred);
- a retention matrix (audit logs kept at least a year, reconciled with minimisation);
- a breach runbook (72 hours to the Data Protection Board), rehearsed once;
- a DPO contact and grievance process;
- a DPIA if designated a Significant Data Fiduciary;
- data residency in India.

**Also:**
- CERT-In 6-hour incident reporting;
- VAPT (outside penetration testing) before any real users;
- an OWASP ASVS Level 2 self-assessment;
- dependency scanning, an SBOM, a vulnerability disclosure policy;
- vendor DPAs with zero-retention terms;
- cyber insurance.

**Legal and clinical:**
- a clinical advisor and an AI hazard log;
- a CDSCO MDSW classification opinion for T2 features;
- an e-signature validity opinion;
- children's data rules;
- ABDM M1, then M3, certification (slow: plan for months).

### 5.5 AI and ML (planned; none built)

**Prerequisites, before any model touches a report:**
- a model gateway (with `data_class` routing, a boot guard that refuses free-tier providers in production, budgets and fallbacks) and a `model_runs` table (R4, R5);
- an evaluation harness with gold sets;
- red-team suites in CI;
- benchmarks on the target GPU, feeding the cost model.

**Stage gates:**

| Gate | Criteria |
|:---|:---|
| G1 → beta | Gateway enforced; zero PHI to the free tier in a one-week log audit; gold set of at least 200 reports |
| G2 → T2 features live | Clinical advisor sign-off; MDSW opinion `[VERIFY]`; the verifier blocks 100% of seeded wrong-number briefs |
| G3 → real PHI in the assistant | Self-hosted, or a paid zero-retention agreement; 30+ adversarial prompts pass; citation precision of at least 98% |
| G4 → lab features | A letter of intent from a partner lab; fewer than 1 false alarm per 50 reports `[ASSUMPTION]` |

**Capabilities.** There are 34 in total; the IDs are kept for reference.

| Area | Capabilities | Phase |
|:---|:---|:---|
| **Document intelligence** | DI-2 document type classifier · DI-3 layout parsing with boxes (pdfplumber; PaddleOCR-VL for images) · **DI-4 pointer-based extraction** (the model cites table cells and code reads the values, so it can't invent numbers) · DI-5 a second OCR read of each value cell (catches 7.4 → 74) · DI-6 calibrated confidence with a conformal auto-accept error of at most 1% · DI-7 LOINC mapping with an Indian name lexicon · DI-8 UCUM units and deterministic conversions · DI-9 per-lab reference ranges · DI-10 a "this may be someone else's report" check · DI-11 duplicate detection · DI-12 learning from corrections (opt-in) · DI-13 prescription parsing (`1-0-1` notation, brand to generic) · DI-1 photo quality checks on the device | Beta; DI-2 earlier |
| **Longitudinal** | **LB-1 RCV significance** (backend built; UI and real figures still to do) · LB-2 personal baseline · LB-3 descriptive trend and change points · LB-4 cross-lab comparability · LB-5 eGFR (CKD-EPI 2021), eAG and non-HDL (clinician-only) · LB-6 doctor-set test reminders · LB-7 panel completeness | Beta |
| **Clinician copilot** | **CC-1 cited pre-consult brief:** a deterministic facts table → model sentences citing fact IDs → a verifier (numbers contained, direction words, no advice language) → one retry → a template fallback · CC-2 since last visit · CC-3 medication timeline (association, never causation) · CC-4 clinician questions through typed tools · CC-5 FHIR International Patient Summary (IPS) export | v0 first; the rest beta and later |
| **Patient assistant** | PA-1 assistant v2 (typed tools, sentences streamed only after verification) · PA-2 reading-level glossary · **PA-3 Hindi**, with numbers and test names locked · PA-4 voice in and out · PA-5 "questions to ask your doctor" · PA-6 red flags (rules built; classifier not) · PA-7 consent drafts from plain language (always confirmed by a tap) | Hindi first; voice later |
| **Trust and safety** | **TS-1 PDF forensics** (edits saved after creation, editor producer strings, font anomalies, overlay boxes, text that doesn't match the image) · TS-2 issuer template fingerprints · TS-3 access anomaly alerts · TS-4 prompt-injection defence · TS-5 PHI de-identification (ABHA, Aadhaar, PAN, phone numbers) | TS-1 first |
| **Lab (B2B)** | IL-1 pre-issuance checks · IL-2 specimen mix-up checks · IL-3 lab test-code to LOINC mapping · IL-4 ABDM FHIR bundles | Needs a partner lab |

**Model plan.** Nothing is chosen until it passes our own gold set.
- **OCR:** PaddleOCR-VL.
- **Extraction:** Gemma 4 26B MoE via vLLM, with JSON-schema output.
- **Phrasing:** MedGemma 1.5 or Gemma 4 31B.
- **Embeddings:** BGE-M3.
- **Hindi:** IndicTrans or Sarvam.
- **Speech:** IndicASR.

All self-hosted in India for PHI. Free tiers are for synthetic data only.

**Evaluation targets (beta):**

| Measure | Target |
|:---|:---|
| Gold set | At least 200 reports: 40% digital, 20% scans, 40% photos; double-annotated |
| Field accuracy | At least 97% on digital reports, at least 88% on photos |
| Auto-accepted errors | At most 1% |
| Values needing review | At most 15% on digital reports, at most 35% on photos |
| Assistant citation precision | At least 98% |
| Brief verifier | Rejects 100% of 500 seeded wrong narratives |
| Red-team suite | At least 30 injection and 50 advice-seeking prompts, all passed |
| Forensic false "strong" signals on clean files | At most 0.5% |

### 5.6 Design and frontend

- **The Seal** (`VerificationSequence`): the one authored animation, driven by real events:
  1. the ring draws as bytes are hashed;
  2. "Reading the public record…";
  3. match (the check draws and the ink spreads, about 700 ms), mismatch (a calm red rule, no shake), or pending (a dashed ring).

  Its result is announced in the drawer, not in a toast.
- **Not yet on screen:** the SealBadge trust ladder, a compare view, significance lines, and the "check answers" review table with reasons.
- **Upload progress** from real server-sent events, not timers.
- **Design System v2:**
  - DTCG 2025.10 tokens built with Style Dictionary v5 into Tailwind v4 `@theme`;
  - shadcn/ui on Base UI primitives, and React Aria for dates;
  - a contrast gate in CI;
  - Storybook (or Ladle) with axe and visual regression.

  Note that Design Plan 02 assumed Inter, which DESIGN.md v1.4 retired; follow DESIGN.md.
- **Hindi:** `next-intl` with `en` and `hi`, Noto Sans Devanagari, and `en-IN` formats; layouts tested at +30% text length.
- **Performance budget (dashboard, mobile):**

  | Measure | Target |
  |:---|:---|
  | Initial JavaScript | At most 130 KB (gzipped) |
  | Motion JavaScript | At most 15 KB (gzipped) |
  | Largest Contentful Paint (LCP) | At most 2.5 s |
  | Interaction to Next Paint (INP) | At most 200 ms |
  | Cumulative Layout Shift (CLS) | At most 0.05 |

- **Open from the frontend audit:** show the real dashboard on the landing page (Slice 11).

### 5.7 Business validation (the biggest gap)

- 15–20 patient and GP interviews.
- One design-partner lab and one clinic.
- Willingness to pay for signed issuance and verification.
- Insurer and TPA conversations.
- Pricing, CAC/LTV and unit economics.
- How a lab's system would integrate.
- A growth loop beyond doctor links.

Until this exists, the project is a strong technical plan attached to an unvalidated business hypothesis.

---

## 6. Planned data model changes

| Table or change | For |
|:---|:---|
| `patient_profiles`, `doctor_profiles`, `institutions`, `institution_members`, `care_relationships`, `documents.issuer_inst_id`, `access_events.on_behalf_of` | Phases A and B |
| `anchor_batches`, `anchor_leaves`; document status `confirmed`; `anchor_status` | Blockchain phase 5 |
| `model_runs`, `ai_feedback` | AI platform (R5) |
| `analyte_catalog` (LOINC, synonyms, UCUM, plausibility, CVs), `lab_reference_ranges`, `analyte_mappings`, `extraction_candidates`, `lab_analytical_cv` | Document intelligence and RCV |
| `briefs`, `medications`, `care_plans` | Clinician copilot, reminders |
| `document_signals`, `access_anomalies` | Trust and safety |
| `chunks` (embedding `halfvec(1024)`) | Assistant retrieval (exact search per patient) |
| `issuance_checks`, `lab_test_master` | Lab features |

---

## 7. Costs and other numbers

| Stage | Monthly cost |
|:---|:---|
| Prototype on free tiers (synthetic data only; free tiers pause and sleep) | ₹0–100 |
| Private beta (a few hundred users) | ₹5,200–10,500 |
| About 50,000 monthly users | ₹2.5–7.5 lakh (top-down estimate) |

**AI costs** (illustrative): about ₹0.27 of GPU compute per report. Idle GPU time dominates at beta scale: one always-on GPU costs about ₹1.1 lakh a month. Envelope: at most ₹2 per report and ₹0.50 per answer `[ASSUMPTION]`.

**Gas:** about 48,000 per anchor (measured); batching makes the cost per document approach zero.

**Product targets:**

| Measure | Target |
|:---|:---|
| Upload to summary (median) | Under 45 s |
| Grant or revoke takes effect | Within 2 s |
| Dashboard load (95th percentile) | Under 2 s |
| Tampered file detected | 100% |
| Beta activation (first report within 24 hours) | At least 60% |

---

## 8. Open decisions

| Decision | Default |
|:---|:---|
| Sign-in: phone code, email or both | Phone code, with email as a fallback |
| Who verifies doctors | A manual admin queue (check whether the national medical register has an API) |
| A design-partner lab for signed reports | A simulated, labelled demo lab |
| Caregivers before or after the doctor features | After |
| Keep mock-data mode after real sign-in | Landing page only |
| Which old documents to delete now that these three exist | Owner's call |

---

## 9. Where the old documents went

On 28 Nov 2026 these three files replaced the earlier documents, which were removed. With the root files (README, AGENTS, DESIGN, PRODUCT), they now hold the project's working knowledge. The full earlier text is in git history at commit `a3a83e4` (for example, `git show a3a83e4:docs/ai-ml/01-Document-Intelligence-v2.md`). Their content maps like this:

| Old document | Now covered in |
|:---|:---|
| `docs/CONTEXT.md`, `docs/MediChain-Explained.md`, `handoff.md` | STATUS.md, TECHNICAL.md |
| `foundation/01-Deep-Analysis.md`, `02-PRD.md`, `pros-and-cons.md`, `Design-context.md` | This file, §1–§4 and §5.7 |
| `foundation/03-Tech-Spec.md` | TECHNICAL.md (as built); this file §5–§6 (planned) |
| `foundation/04-Implementation-Plans.md`, `05-Core-Features-Plan.md`, `06-Blockchain-Implementation-Plan.md` | This file, §5 |
| `ai-ml/00`–`07` | This file, §4.1, §4.2 and §5.5. The plans hold full designs: schemas, prompts, task estimates and model sources |
| `design/01`–`06` | This file, §4.3 and §5.6; DESIGN.md. Plans 05 and 06 are implemented; their audit trail stays in git history |
| `reference/MediChain_AI_Blueprint.pdf` | The original 44-page source; archived |
