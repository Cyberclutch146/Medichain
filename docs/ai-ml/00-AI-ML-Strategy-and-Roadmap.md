# MediChain AI — AI/ML Strategy & Expansion Roadmap

> **Version:** 1.0 · **Date:** 18 November 2026
> **Status:** Proposed — extends Pillar 2 of the [README](../../README.md#52-aiml-document-intelligence--rag) and Section 8 of the [Tech Spec](../foundation/03-Tech-Spec.md#8-aiml-pipeline)
> **Audience:** Founders, engineers, AI coding agents, clinical advisor
> **Tag convention:** `[FACT]` = verified against a source listed in §11 · `[ASSUMPTION]` = planning assumption · `[VERIFY]` = must be re-checked against a primary source before money or real data is committed

---

## Table of Contents

1. [Why Expand the AI Layer — and Why Carefully](#1-why-expand-the-ai-layer--and-why-carefully)
2. [Design Rules for Every AI Feature](#2-design-rules-for-every-ai-feature)
3. [Regulatory Risk Tiers](#3-regulatory-risk-tiers)
4. [Opportunity Catalogue (34 Capabilities)](#4-opportunity-catalogue-34-capabilities)
5. [Prioritisation Matrix](#5-prioritisation-matrix)
6. [Target AI Architecture](#6-target-ai-architecture)
7. [Model Strategy (November 2026)](#7-model-strategy-november-2026)
8. [Phased Roadmap](#8-phased-roadmap)
9. [Implementation Plan Index](#9-implementation-plan-index)
10. [Explicit Non-Goals & Deferred Ideas](#10-explicit-non-goals--deferred-ideas)
11. [Sources](#11-sources)

---

## 1. Why Expand the AI Layer — and Why Carefully

The [pros-and-cons review](../foundation/pros-and-cons.md#31-the-central-strategic-contradiction-p0) makes the central point: *upload + extraction + summary + chat* is **commoditised**. Aarogya Setu 2.0 already ships Gemma 4–powered lab digitisation mapped to FHIR via Google's open Medical Data Toolkit `[FACT]`. Adding *more of the same* AI does not create a moat.

So this roadmap does **not** add AI for its own sake. Every capability below must strengthen at least one of MediChain's three defensible promises:

| Promise | How AI/ML can strengthen it (without becoming the product) |
|:---|:---|
| **1. Provably authentic records** | Forensic signals for *unsigned* uploads, issuer-template fingerprinting, pre-issuance QA for labs, duplicate detection |
| **2. Radical access transparency** | Anomaly detection on the hash-chained audit log, plain-language access explanations, natural-language consent drafting |
| **3. Clinician-ready synthesis** | Statistically grounded "is this change real?" analysis, cited pre-consult briefs, medication-to-biomarker timelines, cross-lab comparability |

Where AI cannot strengthen these promises, it is either a **commodity input** (OCR, translation — buy or use open models, don't differentiate on them) or it is **out of scope** (diagnosis, dosing, risk prediction for patients).

```mermaid
flowchart LR
    subgraph COMMODITY["Commodity inputs (use open models)"]
        C1["OCR / VLM parsing"]
        C2["Translation & speech"]
        C3["Embeddings"]
    end
    subgraph DIFFERENTIATED["Differentiated intelligence (build)"]
        D1["Authenticity signals\n& issuer fingerprints"]
        D2["Significance-aware\nlongitudinal analytics"]
        D3["Cited clinician brief"]
        D4["Audit-log anomaly\ndetection"]
        D5["Lab pre-issuance QA\n& delta checks"]
    end
    subgraph GUARDED["Guardrails (non-negotiable)"]
        G1["Human confirmation gate"]
        G2["Citations verified before display"]
        G3["PHI routing policy"]
        G4["Eval gates in CI"]
    end
    COMMODITY --> DIFFERENTIATED
    GUARDED -.governs.-> DIFFERENTIATED
```

---

## 2. Design Rules for Every AI Feature

These rules are binding for the plans in this folder and are mirrored in [`AGENTS.md`](../../AGENTS.md).

| # | Rule | Why |
|---|------|-----|
| R1 | **Numbers come from code, words come from models.** Any number shown to a user (deltas, eGFR, averages, significance) is computed by deterministic, unit-tested functions. LLMs may only *phrase* facts they are handed. | LLM arithmetic and unit handling is unreliable; a wrong number in health is a safety incident. |
| R2 | **Every generated claim carries a citation** to an `observation_id` or `(document_id, page, bbox)`, and citations are **verified before display**. | Invalid citations destroy trust faster than no citations (see [AI Interaction Patterns](../design/04-AI-Interaction-Patterns.md)). |
| R3 | **Nothing enters permanent analytic storage without human confirmation** when confidence is below the calibrated threshold or a validation rule fires. | Preserves the existing Stage-6 safety gate. |
| R4 | **PHI routing is enforced in code, not policy documents.** Every model call carries a `data_class` (`synthetic`, `deidentified`, `phi`); the model gateway refuses `phi` to any provider not on the approved list. | Implements ADR-03 mechanically. |
| R5 | **Every AI output is traceable** to a `model_run_id` (model, version, prompt hash, parameters). | Enables recall: "which observations did extractor v1.3 produce?" |
| R6 | **No free-form SQL, no free-form tool access.** Assistants call typed, parameterised, policy-checked functions only. | Closes the RAG "SQL tool" ambiguity flagged in [pros-and-cons §3.5 #14](../foundation/pros-and-cons.md#35-technical-inconsistencies-and-defects-p0p1). |
| R7 | **Signals, not verdicts.** Forensic, anomaly and QA models produce *explainable signals* with evidence; humans decide. | False accusations ("this report is fake") are a legal and trust risk. |
| R8 | **Eval before ship.** Each capability has a gold set, a metric, and a CI threshold before it can be enabled for real users. | Regression protection and regulatory evidence. |
| R9 | **Patient-facing ≠ clinician-facing.** Some outputs (derived metrics, medication timelines) are clinician-only until the clinical advisor signs off. | Different risk, literacy and liability profiles. |
| R10 | **Degrade to deterministic.** If a model is unavailable or fails a check, the feature falls back to a template or is hidden — it never shows a half-verified answer. | Free-tier and self-hosted model availability is not guaranteed. |

---

## 3. Regulatory Risk Tiers

CDSCO finalised its guidance on **Medical Device Software (MDSW)** in July 2026, explicitly covering AI/ML software with a medical purpose; AI use does not by itself set the device class — the MDR 2017 rules do `[FACT]` `[VERIFY: read the primary circular CDSCO/MD/GD/MDSW/01/2026]`. In February 2026 MoHFW launched **SAHI** (Strategy for AI in Healthcare for India) as the policy layer and **BODH** (built by IIT Kanpur with NHA) as a pre-deployment validation mechanism `[FACT]`.

Every capability is therefore assigned a tier. The tier drives who may see the output, what evidence is required, and whether a regulatory opinion is needed before launch.

| Tier | Definition | Examples | Gate before real users |
|:---:|:---|:---|:---|
| **T0 — Operational** | No medical purpose; supports security, operations or data handling | Image quality gate, de-identification, audit anomaly detection, duplicate detection | Standard eval + security review |
| **T1 — Informational** | Restates or organises the patient's *own verified* data without interpretation beyond the lab's own flags | Plain-language summaries, translation, trend charts of verified values, test-due reminders set by a doctor | Eval + clinical-advisor content review |
| **T2 — Clinician support** | Derives new clinical quantities or prioritises information for a clinician | Reference-change-value significance, eGFR, pre-consult brief ordering, lab delta checks | Clinical advisor sign-off + **written CDSCO MDSW classification opinion** `[VERIFY]` + BODH-style validation |
| **T3 — Predictive / diagnostic** | Predicts future state, risk, or suggests diagnosis/treatment | HbA1c forecasting, CVD risk prediction, drug interaction advice | **Out of scope.** Research sandbox on synthetic data only |

> [!IMPORTANT]
> A feature's tier is decided by **what the user sees and how it is worded**, not by the algorithm. "Your creatinine changed by more than expected day-to-day variation" (T2, clinician-only) is different from "Your kidneys are getting worse" (T3 — never shipped).

---

## 4. Opportunity Catalogue (34 Capabilities)

IDs are stable and referenced by the per-area plans. **Tier** per §3.

### 4.1 Document Intelligence v2 → [Plan 01](./01-Document-Intelligence-v2.md)

| ID | Capability | Tier | One-line value |
|:---|:---|:---:|:---|
| DI-1 | On-device capture quality gate (blur, glare, skew, crop) | T0 | Fewer bad photos → fewer OCR errors, no PHI leaves the phone |
| DI-2 | Document type classifier (lab / Rx / discharge / imaging / bill / vaccine) | T0 | Routes to the right schema; rejects non-medical uploads |
| DI-3 | Layout-aware parsing (tables, multi-column, headers) with bboxes | T0 | Accurate row/column association for lab tables |
| DI-4 | Schema-constrained extraction with grammar-enforced JSON | T1 | Eliminates malformed output, enforces field types |
| DI-5 | Crop re-read verification ("extract → re-OCR crop → agree") | T0 | Catches 7.4 → 74 decimal errors |
| DI-6 | Calibrated confidence + conformal auto-accept threshold | T0 | Statistical guarantee on error rate of auto-accepted values |
| DI-7 | Analyte normalisation to LOINC (hybrid lexical + embedding + LLM rerank) with Indian synonym lexicon | T0 | "FBS", "Sr. Creatinine", "S. TSH" map to canonical codes |
| DI-8 | Unit string → UCUM mapping + deterministic conversion | T0 | Never silently mix mg/dL and mmol/L |
| DI-9 | Reference-range extraction & per-lab range registry (age/sex aware) | T1 | Correct flags per lab, not a global table |
| DI-10 | Patient identity consistency check (Indic transliteration-aware) | T0 | Warns "this report may belong to someone else" |
| DI-11 | Near-duplicate detection (perceptual hash + value fingerprint) | T0 | Same report uploaded as photo and PDF is merged |
| DI-12 | Correction-driven active learning loop (consented) | T0 | Each correction improves the next extraction |
| DI-13 | Prescription parsing incl. brand → generic (salt) normalisation | T1 | Feeds medication timeline; always human-confirmed |

### 4.2 Longitudinal Biomarker Intelligence → [Plan 02](./02-Longitudinal-Biomarker-Intelligence.md)

| ID | Capability | Tier | One-line value |
|:---|:---|:---:|:---|
| LB-1 | Reference Change Value (RCV) significance between two results | T2 | Answers "did it really change, or is it noise?" |
| LB-2 | Personal baseline (robust median/MAD) vs population range | T1 | "Unusual *for you*" without diagnosing |
| LB-3 | Trend & change-point detection on irregular series (Theil–Sen, Mann–Kendall, BOCPD) | T2 | Descriptive "steady improvement since March" |
| LB-4 | Cross-lab / cross-method comparability annotation | T1 | Flags HbA1c method changes between labs |
| LB-5 | Derived metrics via validated equations (eGFR CKD-EPI 2021, eAG, non-HDL) | T2 | Clinician sees standard derived values, computed in code |
| LB-6 | Test-due reminders from doctor-set intervals | T1 | Closes care gaps without the app deciding care |
| LB-7 | Panel completeness view for clinicians | T2 | "No UACR on record in 14 months" |

### 4.3 Clinician Copilot → [Plan 03](./03-Clinician-Copilot-and-Pre-Consult-Brief.md)

| ID | Capability | Tier | One-line value |
|:---|:---|:---:|:---|
| CC-1 | Pre-consult brief: facts table → cited narrative with numeric verification | T2 | The killer 1-pager, now trustworthy line by line |
| CC-2 | "Since last visit" diff | T2 | What is new since the doctor last opened the record |
| CC-3 | Medication timeline overlaid on biomarkers (association, never causation) | T2 | See metformin start alongside HbA1c descent |
| CC-4 | Clinician natural-language query over consented records (typed tools) | T2 | "Show creatinine with dates since 2024" |
| CC-5 | Referral / International Patient Summary (IPS) export | T1 | FHIR bundle + PDF, deterministic |

### 4.4 Patient Assistant, Multilingual & Voice → [Plan 04](./04-Patient-Assistant-Multilingual-Voice.md)

| ID | Capability | Tier | One-line value |
|:---|:---|:---:|:---|
| PA-1 | Grounded assistant v2: typed tools, verified citations, streaming | T1 | Safer, auditable Q&A |
| PA-2 | Reading-level-adaptive explanations with vetted glossary | T1 | Plain words at the patient's literacy level |
| PA-3 | Terminology-locked Indic translation (Hindi first) | T1 | Summaries in the patient's language without mistranslated analytes |
| PA-4 | Voice in / voice out (Indic ASR + TTS) | T1 | Low-literacy and elderly users |
| PA-5 | "Questions to ask your doctor" from flagged items | T1 | Better 8-minute consults |
| PA-6 | Red-flag symptom escalation (rules + classifier) | T1 | Directs to emergency care instead of chatting |
| PA-7 | Natural-language consent drafting ("share my sugar reports with Dr. Rao for a week") | T0 | Faster, clearer consent — always confirmed by the patient |

### 4.5 Trust, Safety & Security ML → [Plan 05](./05-Trust-Safety-and-Security-ML.md)

| ID | Capability | Tier | One-line value |
|:---|:---|:---:|:---|
| TS-1 | PDF structural forensics (incremental updates, producer changes, font anomalies) | T0 | "This PDF was edited after it was created" signal for unsigned uploads |
| TS-2 | Issuer template fingerprinting | T0 | Upload claims City Diagnostics but layout doesn't match |
| TS-3 | Audit-log access anomaly detection | T0 | Alerts patient to unusual access patterns |
| TS-4 | Prompt-injection detection on document text | T0 | Protects the assistant from hostile PDFs |
| TS-5 | PHI de-identification with Indian recognisers (ABHA, Aadhaar, PAN, phone, PIN) | T0 | Safe logs, analytics and training data |

### 4.6 Issuer & Lab Intelligence → [Plan 07](./07-Issuer-and-Lab-Intelligence.md)

| ID | Capability | Tier | One-line value |
|:---|:---|:---:|:---|
| IL-1 | Pre-issuance report QA (missing units, impossible values, demographic mismatch) | T0 | Labs catch errors *before* signing |
| IL-2 | ML-assisted delta checks (specimen mix-up detection) | T2 (lab-facing) | Classic lab QC, improved |
| IL-3 | Assisted LIS test-code → LOINC mapping | T0 | One-time onboarding effort drops from days to hours |
| IL-4 | Auto-generated FHIR DiagnosticReport bundles for ABDM | T1 | Interop without manual mapping |

### 4.7 Platform → [Plan 06](./06-MLOps-Evaluation-and-Governance.md)

Model gateway, PHI routing, model registry, evaluation harness, drift monitoring, red-teaming, model cards, cost model, and regulatory evidence packs — the shared substrate for all of the above.

---

## 5. Prioritisation Matrix

Scores 1–5 (5 = best). **Wedge** = how much it strengthens the three promises in §1. **Risk** is inverted (5 = lowest regulatory/safety risk). **Data** = do we have (or can we synthesise) the data today?

| ID | Capability | User value | Wedge | Ease | Risk | Data | **Total /25** | Phase |
|:---|:---|:---:|:---:|:---:|:---:|:---:|:---:|:---|
| TS-1 | PDF structural forensics | 4 | 5 | 4 | 5 | 4 | **22** | 🟢 Hackathon+ |
| LB-1 | RCV significance | 5 | 5 | 4 | 3 | 5 | **22** | 🟢 Hackathon+ |
| CC-1 | Cited pre-consult brief | 5 | 5 | 3 | 3 | 4 | **20** | 🟢 Hackathon+ |
| DI-7 | LOINC normalisation + Indian lexicon | 4 | 4 | 3 | 5 | 4 | **20** | 🟡 Beta |
| DI-6 | Calibrated confidence + conformal threshold | 4 | 4 | 3 | 5 | 3 | **19** | 🟡 Beta |
| TS-3 | Audit-log anomaly detection | 4 | 5 | 3 | 5 | 2 | **19** | 🟡 Beta |
| PA-3 | Terminology-locked Hindi translation | 5 | 3 | 3 | 4 | 4 | **19** | 🟢 Hackathon+ |
| DI-5 | Crop re-read verification | 4 | 3 | 4 | 5 | 3 | **19** | 🟡 Beta |
| IL-1 | Lab pre-issuance QA | 4 | 5 | 3 | 5 | 2 | **19** | 🟡 Beta (with design-partner lab) |
| DI-1 | On-device capture quality gate | 4 | 2 | 4 | 5 | 4 | **19** | 🟡 Beta |
| LB-5 | Derived metrics (eGFR, eAG) | 4 | 4 | 5 | 2 | 4 | **19** | 🟡 Beta (clinician-only) |
| PA-7 | NL consent drafting | 3 | 5 | 4 | 5 | 2 | **19** | 🟡 Beta |
| DI-2 | Document type classifier | 3 | 3 | 5 | 5 | 3 | **19** | 🟢 Hackathon+ |
| PA-1 | Assistant v2 (typed tools) | 4 | 3 | 3 | 4 | 4 | **18** | 🟡 Beta |
| DI-10 | Identity consistency check | 4 | 4 | 3 | 5 | 2 | **18** | 🟡 Beta |
| TS-5 | PHI de-identification | 2 | 4 | 4 | 5 | 3 | **18** | 🟡 Beta (prerequisite for DI-12) |
| CC-3 | Medication timeline | 5 | 4 | 2 | 3 | 2 | **16** | 🔵 Vision |
| TS-2 | Issuer template fingerprinting | 3 | 5 | 2 | 5 | 1 | **16** | 🔵 Vision (needs issuer corpus) |
| PA-4 | Voice in/out | 4 | 2 | 3 | 4 | 3 | **16** | 🔵 Vision |
| IL-2 | ML delta checks | 3 | 4 | 2 | 3 | 1 | **13** | 🔵 Vision (lab data needed) |
| — | HbA1c forecasting / risk prediction | 3 | 1 | 2 | 1 | 1 | **8** | ⛔ Out of scope (T3) |

> [!TIP]
> The three 🟢 **Hackathon+** items (TS-1, LB-1, CC-1) directly answer the pros-and-cons critique: they make the demo about *authenticity and clinician synthesis* rather than commoditised summarisation. TS-1 is especially strong next to the hash-verification moment: *"Even without an issuer signature, we can show this PDF was modified after it was created."*

---

## 6. Target AI Architecture

```mermaid
graph TB
    subgraph CLIENT["Client"]
        CAP["Capture quality gate\n(on-device, DI-1)"]
        UI["Patient / Doctor / Lab UI"]
    end

    subgraph API["FastAPI — single trust boundary"]
        POL["policy.py\ncan_read / can_write"]
        AUD["audit.py\nhash chain"]
        ORCH["AI orchestration\n(app/ai/pipelines)"]
        TOOLS["Typed tools\n(app/ai/tools)\npolicy-checked"]
        CALC["Deterministic calculators\n(app/ai/calc)\nRCV · eGFR · deltas · UCUM"]
    end

    subgraph GATEWAY["Model Gateway (app/ai/gateway)"]
        ROUTE["Router + PHI policy\n(data_class enforcement)"]
        REG["Model registry\nmodel_run_id provenance"]
        CACHE["Response cache\n(non-PHI only)"]
    end

    subgraph MODELS["Model Providers"]
        SELF["Self-hosted (India region)\nvLLM: Gemma 4 26B/31B · MedGemma 1.5\nPaddleOCR-VL · embeddings"]
        PAID["Paid API with zero-retention DPA\n(PHI allowed only if contract verified)"]
        FREE["Free-tier API\n(synthetic data ONLY)"]
        EDGE["On-device: Gemma 4 E2B/E4B,\nimage-quality CNN"]
    end

    subgraph DATA["Data"]
        PG["Postgres: observations, model_runs,\nanalyte_catalog, briefs, signals"]
        VEC["pgvector: chunks (halfvec)"]
        EVAL["Eval store: gold sets,\nrun results, calibration"]
    end

    UI --> POL --> ORCH
    CAP --> UI
    ORCH --> TOOLS --> POL
    ORCH --> CALC
    ORCH --> ROUTE
    ROUTE --> SELF
    ROUTE --> PAID
    ROUTE -. "synthetic only" .-> FREE
    ROUTE --> REG --> PG
    TOOLS --> PG
    TOOLS --> VEC
    ORCH --> AUD
    EVAL -.gates.-> REG
```

### 6.1 Proposed backend layout (extends Tech Spec §4.1)

```
backend/app/ai/
├── gateway/
│   ├── router.py          # provider selection, retries, timeouts, fallbacks
│   ├── policy.py          # data_class → allowed providers (R4)
│   ├── providers/         # vllm.py, paid_api.py, free_api.py (synthetic), local_ocr.py
│   └── registry.py        # model_runs: model, version, prompt_hash, params, latency, cost
├── pipelines/
│   ├── document_intel/    # Plan 01
│   ├── longitudinal/      # Plan 02
│   ├── briefing/          # Plan 03
│   ├── assistant/         # Plan 04
│   ├── forensics/         # Plan 05
│   └── issuer_qa/         # Plan 07
├── tools/                 # typed, policy-checked retrieval functions (R6)
├── calc/                  # deterministic clinical maths (R1) — 100% unit-tested
├── prompts/               # versioned prompt templates (hash recorded per run)
├── guards/                # citation verifier, numeric verifier, refusal & escalation
└── eval/                  # harness, gold-set loaders, metrics, CI entry points
```

### 6.2 New / changed data entities (summary — full DDL in each plan)

| Entity | Purpose | Introduced by |
|:---|:---|:---|
| `model_runs` | Provenance for every model call (R5) | Plan 06 |
| `analyte_catalog` | LOINC code, synonyms (incl. Indian lab variants), UCUM unit, plausibility bounds, biological variation (CVi, CVa) | Plans 01, 02 |
| `lab_reference_ranges` | Per-lab, per-method, age/sex-specific ranges | Plan 01 |
| `observation_revisions` | Original vs corrected values (fixes missing `original_value`) | Plan 01 |
| `extraction_candidates` | Pre-confirmation values with confidence, crop agreement, rule hits | Plan 01 |
| `document_signals` | Forensic and quality signals with evidence | Plan 05 |
| `access_anomalies` | Scored audit-log anomalies with explanations | Plan 05 |
| `briefs` | Generated clinician briefs + facts table + citation map | Plan 03 |
| `medications` | Confirmed medication timeline entries from prescriptions | Plans 01, 03 |
| `ai_feedback` | Thumbs/corrections/flags on AI outputs (consented use) | Plan 06 |
| `chunks` | Text chunks with `embedding halfvec(1024)` | Plan 04 |

---

## 7. Model Strategy (November 2026)

| Task | Hackathon (synthetic only) | Beta / production (real PHI) | Notes |
|:---|:---|:---|:---|
| Layout / OCR | `pdfplumber` text layer → PaddleOCR-VL (0.9B) | Same, self-hosted | PaddleOCR-VL reports ~80 on olmOCR-Bench vs ~75.7 for DeepSeek-OCR `[FACT: aggregator]` `[VERIFY on our gold set]` |
| Structured extraction | Gemini Flash-class (free tier) | **Gemma 4 26B MoE** (≈3.8B active params) self-hosted via vLLM with JSON-schema constrained decoding | Gemma 4 released 2 Apr 2026 under Apache 2.0 `[FACT]` |
| Medical text reasoning / phrasing | Gemini Flash-class | **MedGemma 1.5 4B** (multimodal) or Gemma 4 31B; benchmark both | MedGemma 1.5 released Jan 2026 alongside MedASR `[FACT]` |
| Embeddings | Free-tier embedding API | **BGE-M3** (1024-d, multilingual) self-hosted → `halfvec(1024)` in pgvector ≥ 0.8 with HNSW + iterative scans | `[FACT]` pgvector 0.8 iterative scans fix filtered-ANN under-return |
| LOINC mapping rerank | Same LLM as extraction | Same, constrained to top-k candidates | LabBridge (JMIR 2026) reports 81–90% with hybrid retrieval + constrained LLM `[FACT]` |
| Translation | IndicTrans-family / Bhashini API | Self-hosted IndicTrans (AI4Bharat) or Sarvam open models | `[VERIFY]` current model names and licences |
| Speech | Browser Web Speech (demo only) | IndicASR (AI4Bharat, 22 languages) + Indic TTS; MedASR for English clinical speech | `[VERIFY]` licences |
| On-device | — | Gemma 4 E2B/E4B for capture assistance; small CNN for blur/glare | Keeps raw images on the phone until the user confirms |

> [!WARNING]
> Benchmarks above are from public leaderboards and secondary sources. **No model is selected for production until it passes our own gold-set evaluation** (Plan 06, §4) on Indian lab reports including phone photos and bilingual headers.

### 7.1 Cost guardrails `[ASSUMPTION]`

A bottom-up cost model (Plan 06 §8) replaces the top-down "₹30k–1L/month" estimate in the Tech Spec. Initial planning envelope: **≤ ₹2 of inference per report processed** at beta scale and **≤ ₹0.50 per assistant answer**, measured from `model_runs` and enforced by a daily budget alarm.

---

## 8. Phased Roadmap

```mermaid
gantt
    title AI/ML Expansion Roadmap (aligned to README Roadmap B)
    dateFormat  YYYY-MM-DD
    section Hackathon+ (synthetic data)
    Gateway skeleton + data_class policy      :a1, 2026-11-20, 5d
    TS-1 PDF forensics signals                :a2, after a1, 4d
    LB-1 RCV significance (calc + UI)         :a3, after a1, 4d
    CC-1 Cited pre-consult brief v0           :a4, after a3, 6d
    PA-3 Hindi summary (glossary-locked)      :a5, after a1, 4d
    DI-2 Document type classifier             :a6, after a1, 3d
    section Beta foundation
    Gold set 200+ & eval harness in CI        :b1, 2026-12-15, 30d
    Self-hosted inference (India region)      :b2, 2026-12-20, 30d
    DI-5/6/7/8 extraction hardening           :b3, after b1, 45d
    TS-5 De-identification                    :b4, 2027-01-10, 20d
    TS-3 Audit anomaly detection              :b5, 2027-02-01, 25d
    PA-1 Assistant v2 + PA-7 consent drafting :b6, 2027-02-15, 35d
    IL-1 Lab pre-issuance QA (design partner) :b7, 2027-03-01, 40d
    LB-5 Derived metrics (clinician-only)     :b8, 2027-03-15, 20d
    section Vision
    CC-3 Medication timeline                  :c1, 2027-05-01, 45d
    PA-4 Voice in/out                         :c2, 2027-05-15, 45d
    TS-2 Issuer template fingerprinting       :c3, 2027-06-15, 45d
    IL-2 ML delta checks                      :c4, 2027-07-15, 60d
```

### 8.1 Stage gates

| Gate | Criteria to pass | Owner |
|:---|:---|:---|
| **G1 → Beta** | Gateway enforces `data_class`; zero PHI to free tier in a 1-week log audit; gold set ≥ 200 reports; extraction field accuracy measured per analyte | Eng lead |
| **G2 → T2 features live** | Clinical advisor sign-off; written MDSW classification opinion `[VERIFY]`; numeric verifier blocks 100% of seeded wrong-number briefs | Clinical advisor + counsel |
| **G3 → Real PHI in assistant** | Paid zero-retention DPA or self-hosted only; 30+ adversarial prompt suite passes; citation precision ≥ 98% on eval set | Security lead |
| **G4 → Lab features** | Design-partner lab LOI; IL-1 false-alarm rate acceptable to lab staff (< 1 per 50 reports `[ASSUMPTION]`) | Product |

---

## 9. Implementation Plan Index

| # | Plan | Capabilities | Primary phase |
|:---:|:---|:---|:---|
| 01 | [Document Intelligence v2](./01-Document-Intelligence-v2.md) | DI-1 … DI-13 | Beta |
| 02 | [Longitudinal Biomarker Intelligence](./02-Longitudinal-Biomarker-Intelligence.md) | LB-1 … LB-7 | Hackathon+ → Beta |
| 03 | [Clinician Copilot & Pre-Consult Brief](./03-Clinician-Copilot-and-Pre-Consult-Brief.md) | CC-1 … CC-5 | Hackathon+ → Vision |
| 04 | [Patient Assistant, Multilingual & Voice](./04-Patient-Assistant-Multilingual-Voice.md) | PA-1 … PA-7 | Hackathon+ → Vision |
| 05 | [Trust, Safety & Security ML](./05-Trust-Safety-and-Security-ML.md) | TS-1 … TS-5 | Hackathon+ → Vision |
| 06 | [MLOps, Evaluation & Governance](./06-MLOps-Evaluation-and-Governance.md) | Platform | Continuous |
| 07 | [Issuer & Lab Intelligence](./07-Issuer-and-Lab-Intelligence.md) | IL-1 … IL-4 | Beta → Vision |

UI treatment of every AI output is specified in [Design Plan 04 — AI Interaction Patterns](../design/04-AI-Interaction-Patterns.md).

---

## 10. Explicit Non-Goals & Deferred Ideas

| Idea | Decision | Reason |
|:---|:---|:---|
| Forecasting future HbA1c / disease risk for patients | ⛔ Not built | T3; anxiety-inducing; likely higher-class MDSW; no validated population data |
| Drug–drug interaction advice | ⛔ Not built in-house | Requires licensed, maintained clinical knowledge base and liability cover; revisit via licensed provider for clinicians only |
| Diagnosis suggestions / differential lists | ⛔ Never | Core non-goal in the PRD |
| Ambient clinical scribe (MedASR) | 🔵 Horizon (post-Vision) | Consent and recording-law complexity; not wedge-aligned |
| Federated learning across labs | 🔵 Horizon | Only once ≥ 3 issuer partners exist; see Plan 06 §9 |
| Fine-tuning a proprietary foundation model | ⛔ Not planned | Open models + task-specific adapters are sufficient; differentiation is in data, calibration and workflow |
| Using patient data to train models without separate consent | ⛔ Never | DPDP purpose limitation; training consent is opt-in and separate (Plan 06 §6) |

---

## 11. Sources

Research performed 18 November 2026. Secondary sources are flagged; re-verify before procurement.

- Gemma 4 release (2 Apr 2026, Apache 2.0, E2B/E4B/26B MoE/31B): [9to5Google](https://9to5google.com/2026/04/02/google-gemma-4/), [Engadget](https://engadget.com/ai/google-releases-gemma-4-a-family-of-open-models-built-off-of-gemini-3-160000332.html)
- MedGemma 1.5 & MedASR (Jan 2026): [Google Research blog](https://research.google/blog/next-generation-medical-image-interpretation-with-medgemma-15-and-medical-speech-to-text-with-medasr/), [technical report arXiv 2604.05081](https://arxiv.org/pdf/2604.05081)
- Aarogya Setu 2.0 + Gemma 4 + Medical Data Toolkit (FHIR): [Medical Dialogues](https://medicaldialogues.in/news/health/nha-integrates-google-ai-into-aarogya-setu-20-for-digital-health-records-173984), [Digital Health News](https://www.digitalhealthnews.com/google-brings-ai-models-to-aarogya-setu-2-0-powering-smarter-digital-health-records-across-india)
- PaddleOCR-VL: [arXiv 2510.14528](https://arxiv.org/pdf/2510.14528); olmOCR-Bench comparisons (secondary): [Codesota](https://www.codesota.com/ocr/benchmark/olmocr-bench), [interfaze.ai](https://interfaze.ai/leaderboards/olmocr)
- CDSCO MDSW guidance (July 2026): [Emergo by UL](https://www.emergobyul.com/news/india-cdsco-finalizes-guidance-medical-device-software), [Nishith Desai Associates](https://www.nishithdesai.com/research-and-articles/hotline/pharma-healthcare-update/from-code-to-compliance-decoding-indias-medical-device-software-guidance-15623)
- SAHI & BODH (Feb 2026): [PIB backgrounder](https://pib.gov.in/PressReleasePage.aspx?PRID=2235388), [Insights on India](https://www.insightsonindia.com/2026/02/18/government-launch-sahi-and-bodh-initiatives/)
- LOINC mapping with LLMs (LabBridge): [JMIR 2026](https://www.jmir.org/2026/1/e92499); unit harmonisation (hybrid BM25 + embeddings): [arXiv 2505.00810](https://arxiv.org/html/2505.00810v2)
- pgvector 0.8 iterative scans: [Nile blog](https://www.thenile.dev/blog/pgvector-080), [ClickHouse guide](https://clickhouse.com/resources/engineering/scale-vector-search-postgres)
- Indic language AI (Bhashini, AI4Bharat IndicASR, Sarvam): [Analytics India Magazine](https://analyticsindiamag.com/ai-features/bhashini-ai4bharat-and-sarvam-might-finally-solve-indias-language-divide/), [AIM — AI4Bharat IndicASR](https://analyticsindiamag.com/ai-news-updates/ai4bharat-releases-anudesh-indicasr-rasa-for-indic-language-ai)
- LLM evaluation tooling: [Machine Learning Mastery comparison](https://machinelearningmastery.com/llm-evaluation-frameworks-compared-how-to-actually-measure-what-your-model-does/), [Thoughtworks Radar — DeepEval](https://www.thoughtworks.com/en-ca/radar/languages-and-frameworks/deepeval)
