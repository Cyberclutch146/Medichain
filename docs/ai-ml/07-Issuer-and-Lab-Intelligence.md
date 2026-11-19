# Plan 07 — Issuer & Lab Intelligence (B2B)

> **Version:** 1.0 · **Date:** 18 November 2026 · **Status:** Proposed
> **Capabilities:** IL-1 … IL-4 (see [Strategy §4.6](./00-AI-ML-Strategy-and-Roadmap.md#46-issuer--lab-intelligence--plan-07))
> **Extends:** Lab journey ([PRD §4.3](../foundation/02-PRD.md#43-lab-journey)), FR-13, Subsystem Plan 4 steps 4.13–4.14 ([04-Implementation-Plans.md](../foundation/04-Implementation-Plans.md#8-subsystem-plan-4-access-management--doctor-workflows))
> **Depends on:** [Plan 01](./01-Document-Intelligence-v2.md) (catalog, normaliser), [Plan 05](./05-Trust-Safety-and-Security-ML.md) (TS-2), [Plan 06](./06-MLOps-Evaluation-and-Governance.md); **a design-partner lab** (gate G4)

---

## 1. Why This Plan Exists

The [pros-and-cons review](../foundation/pros-and-cons.md#8-recommended-reframing) recommends treating **labs and clinics as customers and patients as users**, and asks: *"Why will a lab change its workflow to sign reports?"* Signing alone is a cost to the lab. This plan gives the lab **operational value it doesn't have today** at the moment of signing — fewer reissued reports, fewer "is this real?" calls, faster ABDM interoperability — so signed issuance becomes a by-product of a tool the lab wants.

### 1.1 Value hypothesis (to validate with the design-partner lab)

| Lab pain | Capability | Hypothesised value `[ASSUMPTION]` |
|:---|:---|:---|
| Reports reissued for typos, missing units, wrong ranges | **IL-1** pre-issuance QA | Fewer amended reports; lower liability |
| Specimen mix-ups discovered late | **IL-2** delta checks | Earlier catch of mislabelled samples |
| Days of manual mapping to join platforms/ABDM | **IL-3** assisted LOINC mapping | Onboarding in hours |
| ABDM HIP integration effort | **IL-4** FHIR bundle generation | Interop "for free" when issuing through MediChain |
| "Is this report genuine?" calls from clinics/insurers | Signed issuance + public verification | Fewer verification calls |

---

## 2. Lab Issuance Flow (with QA)

```mermaid
sequenceDiagram
    participant LIS as Lab LIS / Export
    participant LP as Lab Portal
    participant QA as IL-1 / IL-2 Engine
    participant API as FastAPI
    participant C as DocumentRegistry
    participant P as Patient

    LIS->>LP: Report PDF + structured export (CSV/HL7/FHIR, if available)
    LP->>QA: Pre-issuance checks
    QA-->>LP: Findings (blocking / warning / info) with locations
    LP->>LP: Lab staff fix or override (reason required)
    LP->>API: Sign (EIP-712 / PAdES) + issue to patient
    API->>C: registerSigned(commitment, issuedAt, signature)
    API->>P: "City Diagnostics issued a signed report"
    API->>API: IL-4 FHIR DiagnosticReport bundle (ABDM-ready)
```

---

## 3. Capability Designs

### IL-1 — Pre-issuance report QA (T0)

Runs on the lab's structured export when available, otherwise on the PDF via Plan 01 extraction. Deterministic rules first; ML only for anomaly scoring.

| Check | Example finding | Severity |
|:---|:---|:---:|
| Missing unit | "HbA1c: 7.4" with no unit | blocking |
| Unit implausible for analyte | Creatinine in `g/dL` | blocking |
| Value outside physiologic plausibility | Haemoglobin 145 g/dL (likely 14.5) | blocking |
| Reference range missing or malformed | "Ref: —" | warning |
| Demographic inconsistency | Sex-specific test inconsistent with recorded sex; paediatric range on adult | warning |
| Range inconsistent with lab's own registry | Range differs from the lab's usual range for the same method | warning |
| Calculated value mismatch | Printed calculated LDL ≠ formula from printed TC/HDL/TG | warning |
| Duplicate analyte rows with different values | Two "Glucose Fasting" rows | warning |
| Header/footer completeness | Missing accreditation number, signatory, collection time | info |

- **ML component (beta+):** per-lab statistical profile of each analyte's result distribution and range; flag reports whose *pattern* is unusual for that lab (e.g., an entire panel shifted — possible calibration issue). Explanations name the analyte and expected band.
- **Override:** lab staff can override any non-blocking finding with a reason; overrides are part of the issuance audit trail.
- **Target:** < 1 false alarm per 50 reports (gate G4) `[ASSUMPTION — tune with the partner]`.

### IL-2 — ML-assisted delta checks (T2, lab-facing only)

- **Classic delta check:** compare a patient's new result with their previous result at the same lab; flag differences beyond analyte-specific limits (can reuse Plan 02 RCV as a principled limit).
- **ML enhancement:** multivariate model over the *panel* (e.g., simultaneous unexplained shifts in MCV, haemoglobin and creatinine) to detect probable **specimen mix-ups**, which univariate delta checks miss. Trained on the lab's own historical data under a data-processing agreement; federated across labs later (Plan 06 §9).
- **Privacy:** uses the *lab's own* prior results only — never data from other labs or the patient's MediChain vault unless the patient has consented to share with that lab.
- **Output:** "Possible sample mix-up: 5 analytes differ from this patient's last panel beyond expected variation." — lab decides.

### IL-3 — Assisted LIS test-code → LOINC mapping (T0)

- Lab uploads its test master (code, name, unit, specimen, method, sample results).
- Plan 01 DI-7 normaliser proposes top-3 LOINC codes per row with confidence; reviewer accepts/changes in a bulk UI; confirmed rows write `analyte_mappings` (per-institution, deterministic thereafter) and seed `lab_reference_ranges` and `lab_analytical_cv`.
- **Target:** ≥ 85% of rows accepted at top-1 for common panels; onboarding a 300-test master in < 1 working day.

### IL-4 — FHIR DiagnosticReport bundles for ABDM (T1)

- Deterministic transform: `DiagnosticReport` + `Observation[]` (LOINC, UCUM, reference ranges, interpretation flags) + `DocumentReference` (PDF, commitment, signature) + `Organization` (HFR ID) + `Practitioner` (HPR ID for signatory).
- Validated against ABDM/NRCeS FHIR profiles `[VERIFY implementation-guide version]`; validation errors block "ABDM-ready" status but not issuance.
- Positions MediChain as an issuance channel that makes the lab ABDM-interoperable as a side effect (supports Phase 5 ABDM work in [Roadmap B](../../README.md#roadmap-b-915-month-production-roadmap)).

---

## 4. Data Model Additions

```sql
CREATE TABLE issuance_checks (
  id bigserial PRIMARY KEY,
  institution_id uuid NOT NULL, draft_id uuid NOT NULL,
  check_code text NOT NULL, severity text CHECK (severity IN ('blocking','warning','info')),
  loinc_code text, location jsonb, message text NOT NULL,
  override_by uuid, override_reason text, overridden_at timestamptz,
  engine_version text NOT NULL, created_at timestamptz DEFAULT now()
);

CREATE TABLE lab_test_master (
  institution_id uuid, local_code text, local_name text, unit text, specimen text, method text,
  proposed_loinc jsonb,          -- top-3 with scores
  confirmed_loinc text, confirmed_by uuid, confirmed_at timestamptz,
  PRIMARY KEY (institution_id, local_code)
);
```

## 5. API

| Method | Path | Role | Description |
|:---|:---|:---|:---|
| `POST` | `/lab/drafts` | lab | Upload PDF + optional structured export → draft |
| `GET` | `/lab/drafts/{id}/checks` | lab | IL-1 / IL-2 findings |
| `POST` | `/lab/drafts/{id}/checks/{cid}/override` | lab | Override with reason |
| `POST` | `/lab/drafts/{id}/issue` | lab | Sign + register + deliver (blocked while blocking findings remain) |
| `POST` | `/lab/test-master` · `GET /lab/test-master/proposals` · `POST /lab/test-master/confirm` | lab | IL-3 |
| `GET` | `/lab/documents/{id}/fhir` | lab, patient | IL-4 bundle |

---

## 6. Work Breakdown

| # | Task | Est. | Depends | Tests |
|:---|:---|:---:|:---|:---|
| 7.1 | Discovery with design-partner lab: export formats, top 10 reissue causes, QA workflow | 3 d | Partner LOI | Interview notes; prioritised rule list |
| 7.2 | Lab draft ingestion (PDF + CSV/HL7/FHIR adapters) | 3 d | Plan 01 | Adapter fixtures |
| 7.3 | IL-1 rule engine + findings UI + overrides | 4 d | 7.1 | Rule fixtures; override audit |
| 7.4 | IL-3 test-master mapping UI | 3 d | Plan 01 DI-7 | Top-1 acceptance on partner master |
| 7.5 | Signing integration (EIP-712 `registerSigned`, PAdES option) | 4 d | Contract v2 | Signature verification E2E |
| 7.6 | IL-4 FHIR transform + validator | 3 d | — | Profile validation |
| 7.7 | IL-1 statistical profiles (per-lab) | 3 d | 3 months partner data | Back-test on historical reissues |
| 7.8 | IL-2 delta checks (univariate → multivariate) | 6 d | Partner data + DPA | Back-test on known mix-ups |

---

## 7. Commercial Notes (for the business plan)

- Package IL-1 + IL-3 + IL-4 + signed issuance as the **lab subscription**; IL-2 as a premium QC add-on.
- Measure in the pilot: amended-report rate before/after, onboarding time, verification-call volume, staff time per report.
- Kill/pivot alignment with [Deep Analysis §10](../foundation/01-Deep-Analysis.md#killpivot-criteria): if no lab pilots within 3 months, keep IL-1/IL-3 as *patient-side* quality features and drop signed issuance.

## 8. Definition of Done

- [ ] Partner lab issues ≥ 100 signed reports through the QA flow in pilot.
- [ ] IL-1 false-alarm rate meets G4; every override has a reason.
- [ ] Test master mapped with ≥ 85% top-1 acceptance.
- [ ] FHIR bundles validate against the current ABDM profiles.
