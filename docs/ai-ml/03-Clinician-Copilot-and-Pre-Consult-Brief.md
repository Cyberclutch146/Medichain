# Plan 03 — Clinician Copilot & Pre-Consult Brief

> **Version:** 1.0 · **Date:** 18 November 2026 · **Status:** Proposed
> **Capabilities:** CC-1 … CC-5 (see [Strategy §4.3](./00-AI-ML-Strategy-and-Roadmap.md#43-clinician-copilot--plan-03))
> **Extends:** `GET /doctor/patients/{id}/summary` ([Tech Spec §7](../foundation/03-Tech-Spec.md#7-core-api-endpoints)), Subsystem Plan 4 step 4.9 ([04-Implementation-Plans.md](../foundation/04-Implementation-Plans.md#8-subsystem-plan-4-access-management--doctor-workflows))
> **Depends on:** [Plan 01](./01-Document-Intelligence-v2.md) (observations, Rx), [Plan 02](./02-Longitudinal-Biomarker-Intelligence.md) (RCV, trends, derived metrics), [Plan 05](./05-Trust-Safety-and-Security-ML.md) (integrity signals)

---

## 1. Goal

The [pros-and-cons review](../foundation/pros-and-cons.md#38-productux-gaps-p1p2) calls the doctor one-pager "likely the killer feature". This plan makes it **trustworthy line by line**: every sentence is generated from a deterministic facts table, cites its sources, and passes a numeric and directional verifier before a clinician ever sees it. If verification fails, the clinician gets a plain template — never an unverified narrative.

**Target user moment:** Dr. Rao has 8 minutes and 40 patients. Before calling Asha in, he opens one screen and in **under 60 seconds** knows: what changed since he last saw her, whether those changes are meaningful, what she's taking, and whether the reports are authentic.

### 1.1 Success metrics

| Metric | Target |
|:---|:---|
| Unsupported or numerically wrong sentences reaching the clinician | **0** (verifier-enforced; seeded-error suite catches 100%) |
| Recall of clinician-labelled "important changes" on brief gold set | ≥ 90% |
| Time for a GP to answer 5 standard questions from the brief (usability test, n ≥ 5) | < 60 s median |
| Brief generation p95 latency | < 8 s (cached thereafter) |
| GP-rated usefulness (design-partner clinic) | ≥ 4/5 |

---

## 2. CC-1 — Brief Generation Pipeline

```mermaid
flowchart TD
    A["Doctor opens patient\n(policy: active consent, scope)"] --> B["Resolve authorised document set\n(consent_documents ∩ confirmed)"]
    B --> C["Facts assembly — deterministic\nPlan 02 calcs · Plan 01 meds · Plan 05 integrity"]
    C --> D["Facts table F1…Fn\n(each with citations)"]
    D --> E["Narrative LLM\n(JSON: sentences[] with fact_ids[])"]
    E --> F{"Verifier\n1 fact IDs exist\n2 numbers ⊂ cited facts\n3 direction words match Δ sign\n4 no diagnosis/treatment language\n5 no out-of-scope facts"}
    F -- pass --> G["Verified brief\nstatus = verified"]
    F -- fail --> H["One regeneration\nwith verifier errors"]
    H --> F2{"Verifier"}
    F2 -- pass --> G
    F2 -- fail --> I["Template-only brief\nstatus = fallback"]
    G --> J["Render one-pager + PDF\n+ write access_event"]
    I --> J
```

### 2.1 Facts table (deterministic)

Each fact is a typed record. The LLM never sees raw documents — only this table.

```json
[
  {"id": "F1", "kind": "latest_value", "analyte": "HbA1c", "loinc": "4548-4",
   "value": 7.4, "unit": "%", "observed_at": "2026-09-04", "lab_flag": "H",
   "cites": [{"observation_id": "obs_91", "document_id": "doc_12", "page": 1}]},
  {"id": "F2", "kind": "change", "analyte": "HbA1c", "from": 8.0, "to": 7.4, "unit": "%",
   "pct_change": -7.5, "rcv_verdict": "exceeds_rcv_down", "from_date": "2026-03-18", "to_date": "2026-09-04",
   "cites": [{"observation_id": "obs_77"}, {"observation_id": "obs_91"}]},
  {"id": "F3", "kind": "latest_value", "analyte": "Creatinine", "value": 1.3, "unit": "mg/dL",
   "lab_flag": "H", "observed_at": "2026-09-04", "cites": [{"observation_id": "obs_93"}]},
  {"id": "F4", "kind": "medication", "generic": "metformin", "strength": "500 mg", "frequency": "1-0-1",
   "started": "2026-01-12", "cites": [{"document_id": "doc_rx_3", "page": 1}]},
  {"id": "F5", "kind": "integrity", "document_id": "doc_12", "status": "issuer_signed_and_anchored"},
  {"id": "F6", "kind": "overdue", "analyte": "UACR", "last_observed_at": "2025-08-02", "interval_days": 365}
]
```

**Fact kinds:** `latest_value`, `change`, `trend`, `new_abnormal_since_last_view`, `derived` (clinician-only), `medication`, `medication_change`, `integrity`, `overdue`, `missing_from_panel`, `patient_question` (only if the patient chose to share questions — Plan 04 PA-5).

**Selection & ordering (deterministic, clinician-tunable):** (1) new abnormal values since last view, (2) changes exceeding RCV, (3) lab-flagged latest values, (4) medication changes, (5) integrity warnings, (6) overdue/missing items. Cap at 12 facts for the narrative; everything remains available in the tables below it.

### 2.2 Narrative generation

- **Model:** Gemma 4 31B or MedGemma 1.5 (benchmark both on the brief gold set); temperature 0.2; JSON-schema constrained:

```json
{"sentences": [{"text": "string (≤ 30 words)", "fact_ids": ["F2"]}], "max_sentences": 6}
```

- **System prompt (abridged):**

```text
You write a factual pre-consultation note for a licensed physician.
Use ONLY the facts provided. Every sentence must list the fact IDs it relies on.
Copy numbers, units and dates exactly as given. Do not compute new numbers.
Describe direction only when a fact provides it. Never suggest a diagnosis,
cause, treatment, dose, or next step. Never mention information not in the facts.
Prefer the order of the facts. Maximum 6 sentences of ≤ 30 words.
```

### 2.3 Verifier (the safety core)

`ai/guards/brief_verifier.py` — pure Python, fully unit-tested:

| Check | Method | On failure |
|:---|:---|:---|
| Fact IDs exist and are in-scope | Set membership against the facts table built for *this* consent | Reject sentence |
| **Numeric containment** | Extract every number, percentage, date and unit token from the sentence (regex + `dateparser` with `en-IN` locale); each must equal a value in the cited facts after canonical formatting | Reject brief → regenerate |
| **Direction consistency** | Lexicon of direction words (`rose`, `increased`, `higher`, `fell`, `decreased`, `lower`, `improved`*, `worsened`*) must match the sign of the cited `change` fact; *evaluative words are banned outright* | Reject brief → regenerate |
| **Clinical-advice lexicon & classifier** | Banned-pattern lexicon (`diagnos*`, `suggest starting`, `increase the dose`, `consider`, drug-class advice) + small classifier trained on synthetic violations | Reject brief → regenerate |
| **Length & count** | ≤ 6 sentences, ≤ 30 words each | Truncate at sentence boundary |

> Seeded-error suite: 500 synthetic narratives with injected wrong numbers, swapped dates, flipped directions and advice phrases. The verifier must reject **100%** in CI (Plan 06 §4).

### 2.4 One-pager layout (rendered from verified data)

1. **Access banner** — consent basis, scope, expiry (existing `AccessBanner`).
2. **What changed** — the verified narrative, each sentence with citation chips that open the source crop (`SourceCropViewer`).
3. **Key results table** — analyte · latest · Δ · RCV verdict · lab flag · sparkline · source link.
4. **Medications** (CC-3) — timeline strip aligned with the results time axis.
5. **Report integrity** — per-source seal status (issuer-signed / anchored / unverified + forensic signals).
6. **Gaps** — overdue / missing items from LB-6/LB-7.
7. **Patient's questions** — only if shared by the patient.
8. Footer — "Generated from N verified reports · brief ID · model_run_id · non-diagnostic".

PDF export via headless Chromium print stylesheet (same tokens), A4, one page; QR code links to the authenticated brief view (not a public URL).

---

## 3. CC-2 — "Since Last Visit" Diff

- `last_view_at` = most recent `access_events` row with `action = 'brief_view'` for (doctor, patient).
- Diff includes: documents confirmed after `last_view_at`; new observations with lab flags; changes exceeding RCV where the *later* point is new; medication changes; consent scope changes.
- Rendered as a compact "New since 4 Sep" section at the top of the brief; empty state: "Nothing new since your last view on 4 Sep."

---

## 4. CC-3 — Medication Timeline (association, never causation)

- Source: confirmed prescriptions (Plan 01 DI-13) + patient-entered medications (explicitly labelled "patient-reported").
- Model: `medications(id, patient_id, generic_name, brand_name, strength, form, frequency_code, start_date, end_date, source_document_id, source_kind, confirmed_by)`.
- Visual: horizontal bars beneath the biomarker chart, shared time axis; change-points from LB-3 shown as small markers on the chart. **No connecting lines, no annotations claiming effect.**
- Copy rule: "Metformin 500 mg 1-0-1 started 12 Jan 2026 (prescription, Dr. Mehta)". Never "since starting metformin, HbA1c fell".
- Interaction checking is **not** built (see [Strategy §10](./00-AI-ML-Strategy-and-Roadmap.md#10-explicit-non-goals--deferred-ideas)).

---

## 5. CC-4 — Clinician Natural-Language Query

- Same typed-tool architecture as the patient assistant ([Plan 04 §2](./04-Patient-Assistant-Multilingual-Voice.md)) plus clinician-only tools: `get_derived_metric`, `get_panel_status`, `get_medications`.
- Answers render as **table or chart first, sentence second**; every row links to its source.
- Example: "Creatinine and eGFR since 2024" → two-column table + small chart + one cited sentence.
- All queries write `access_events(action='clinician_query')` with the tool calls made (not the free text, which may contain PHI).

---

## 6. CC-5 — Referral / International Patient Summary Export

- Deterministic FHIR R4 Bundle: `Composition` (IPS-style) with **Results** (Observations with LOINC + UCUM), **Medication Summary** (MedicationStatements), and **document references** carrying the on-chain commitment and verification URL.
- Align with ABDM FHIR profiles published by NRCeS `[VERIFY current implementation guide version]`.
- PDF rendition reuses the one-pager renderer. Export writes `access_events(action='export')`.

---

## 7. API & Data

| Method | Path | Description |
|:---|:---|:---|
| `GET` | `/doctor/patients/{id}/brief` | Latest verified brief (generates if stale); includes `status: verified \| fallback`, facts, sentences, citations |
| `POST` | `/doctor/patients/{id}/brief/regenerate` | Force regeneration (rate-limited) |
| `GET` | `/doctor/patients/{id}/brief.pdf` | One-page PDF |
| `GET` | `/doctor/patients/{id}/changes?since=` | CC-2 diff |
| `GET` | `/doctor/patients/{id}/medications` | CC-3 timeline |
| `POST` | `/doctor/query` | CC-4 (streaming SSE) |
| `GET` | `/patients/{id}/ips` | CC-5 FHIR Bundle (patient or consented doctor) |

```sql
CREATE TABLE briefs (
  id uuid PRIMARY KEY,
  patient_id uuid NOT NULL, doctor_id uuid NOT NULL, consent_id uuid NOT NULL,
  facts jsonb NOT NULL, sentences jsonb, verification jsonb NOT NULL,
  status text NOT NULL CHECK (status IN ('verified','fallback')),
  source_document_ids uuid[] NOT NULL,
  model_run_id uuid REFERENCES model_runs(id),
  generated_at timestamptz NOT NULL DEFAULT now(),
  invalidated_at timestamptz            -- set when a new document is confirmed or consent changes
);
```

Briefs are **scoped to a consent**: when consent is revoked, the brief becomes inaccessible immediately (policy check) and is purged by the retention job.

---

## 8. Work Breakdown

| # | Task | Est. | Depends | Tests |
|:---|:---|:---:|:---|:---|
| 3.1 | Facts assembler + ordering rules | 2 d | Plans 01, 02 | Snapshot tests on 30 synthetic histories |
| 3.2 | Brief JSON schema + prompt v1 + gateway call | 1 d | Plan 06 gateway | Schema conformance |
| 3.3 | **Verifier** (numeric, direction, lexicon, scope) | 2.5 d | — | Seeded-error suite (500 cases) = 100% rejection |
| 3.4 | Advice classifier (small, synthetic-trained) | 1.5 d | 3.3 | Precision/recall on held-out violations |
| 3.5 | Fallback template renderer | 0.5 d | 3.1 | Always renders with any facts subset |
| 3.6 | Brief UI (narrative + citation chips + tables) | 3 d | Design 04 | Playwright; axe; keyboard |
| 3.7 | PDF renderer (print CSS, one page) | 1.5 d | 3.6 | Visual regression; page-count = 1 |
| 3.8 | Since-last-visit diff | 1 d | audit events | Time-travel fixtures |
| 3.9 | Medication timeline (model, API, UI) | 3 d | Plan 01 DI-13 | Overlap/ordering tests |
| 3.10 | Clinician query (typed tools + table-first UI) | 3 d | Plan 04 tools | Consent-matrix; tool allowlist |
| 3.11 | IPS/FHIR export | 2 d | — | FHIR validator against profile |
| 3.12 | GP usability study (5 participants) | 2 d | 3.6 | Task-time and SUS scores |

**Hackathon+ slice (≈ 3 days):** 3.1 + 3.2 + 3.3 (numeric + scope checks only) + 3.5 + a minimal brief section on the doctor view, using synthetic data and a free-tier model.

---

## 9. Risks & Mitigations

| Risk | Mitigation |
|:---|:---|
| Narrative omits something important | Narrative is a *summary*; full tables always shown below; recall measured on gold set |
| Verifier false rejects → too many fallbacks | Track fallback rate; improve prompt; fallback is still useful and safe |
| Clinicians over-trust AI phrasing | "Generated from verified reports" provenance line; citations on every sentence; non-diagnostic footer |
| Brief leaks out-of-consent data | Facts built only from the consent-scoped document set; scope check in verifier; consent-matrix tests |

---

## 10. Definition of Done

- [ ] Every sentence shown to a clinician has ≥ 1 verified citation, or the brief is labelled `fallback`.
- [ ] Seeded-error suite passes at 100% in CI.
- [ ] Brief and PDF render in < 8 s p95 on the synthetic dataset.
- [ ] GP usability study completed with findings logged and top 3 issues fixed.
