# Plan 02 — Longitudinal Biomarker Intelligence

> **Version:** 1.0 · **Date:** 18 November 2026 · **Status:** Proposed
> **Capabilities:** LB-1 … LB-7 (see [Strategy §4.2](./00-AI-ML-Strategy-and-Roadmap.md#42-longitudinal-biomarker-intelligence--plan-02))
> **Extends:** `GET /analytics/series` and `GET /analytics/compare` ([Tech Spec §7](../foundation/03-Tech-Spec.md#7-core-api-endpoints)); FR-06, FR-07 ([PRD §6](../foundation/02-PRD.md#6-functional-requirements))
> **Depends on:** [Plan 01](./01-Document-Intelligence-v2.md) (`analyte_catalog`, canonical units, `observed_at`, method)

---

## 1. Goal

Answer the patient's first question — **"Am I getting better or worse?"** — and the doctor's — **"What actually changed?"** — with *statistically honest* analytics over verified observations. Most of this plan is **deterministic statistics, not machine learning**, by design (Rule R1). Models are used only to *phrase* results, and every phrase is generated from a fixed, clinically reviewed template set.

> [!IMPORTANT]
> The single most valuable capability here is **LB-1 Reference Change Value**. Patients and GPs routinely over-read small changes ("HbA1c went from 7.4 to 7.2 — great!"). Laboratory medicine already has a standard answer for whether two results differ by more than measurement noise plus normal day-to-day biological variation. Nobody in the Indian PHR market surfaces it.

### 1.1 Success metrics

| Metric | Target |
|:---|:---|
| Calculator correctness vs. published worked examples | 100% (CI-enforced) |
| Patient comprehension of "meaningful change" explainer (5-second test, n ≥ 15) | ≥ 80% correct interpretation |
| Clinician usefulness rating of significance chips (design-partner GPs) | ≥ 4/5 |
| Wrong-direction or wrong-number statements in generated text | 0 (numeric verifier, Plan 03 §4) |

---

## 2. Capability Designs

### LB-1 — Reference Change Value (RCV) significance (T2; patient wording T1-safe)

**Concept.** Two serial results differ "significantly" if the difference exceeds what analytical imprecision (CV<sub>A</sub>) plus within-subject biological variation (CV<sub>I</sub>) would produce by chance.

**Symmetric RCV** (adequate when CVs are small):

$$\mathrm{RCV} = Z \cdot \sqrt{2} \cdot \sqrt{CV_A^2 + CV_I^2}$$

**Log-normal (asymmetric) RCV** (use when CV<sub>I</sub> > ~10%, e.g. triglycerides, ALT):

$$\sigma = \sqrt{\ln(CV_A^2 + 1) + \ln(CV_I^2 + 1)}, \quad \mathrm{RCV}_{up} = e^{Z\sqrt{2}\sigma} - 1, \quad \mathrm{RCV}_{down} = e^{-Z\sqrt{2}\sigma} - 1$$

- Z = 1.96 (two-sided 95%) by default; Z = 1.65 for a pre-specified direction (e.g. "has HbA1c fallen?").
- **CV<sub>I</sub> source:** EFLM Biological Variation Database `[VERIFY licence/terms of reuse]`, stored in `analyte_catalog.cv_intra` with citation and version.
- **CV<sub>A</sub> source:** the issuing lab's stated imprecision when supplied (Plan 07 lab onboarding); otherwise a conservative default per analyte, flagged `cv_a_source = 'default'`.
- **Different labs or methods between the two results** → RCV is **not** computed; the UI says "Different labs — compare with care" (LB-4).

**Worked example (illustrative values `[VERIFY CVs]`):** HbA1c 8.0% → 7.4% (−7.5%). With CV<sub>A</sub> = 2.0%, CV<sub>I</sub> = 1.5%: RCV = 1.96 × 1.414 × √(4.0 + 2.25) ≈ **6.9%**. |−7.5%| > 6.9% → *"This change is larger than normal day-to-day variation."*

**Output contract:**

```json
{
  "analyte": "4548-4",
  "from": {"observation_id": "…", "value": 8.0, "unit": "%", "observed_at": "2026-03-18"},
  "to":   {"observation_id": "…", "value": 7.4, "unit": "%", "observed_at": "2026-09-04"},
  "pct_change": -7.5,
  "rcv": {"down": -6.9, "up": 6.9, "method": "symmetric", "z": 1.96,
          "cv_a": 2.0, "cv_a_source": "lab", "cv_i": 1.5, "cv_i_source": "EFLM BV DB v<…>"},
  "verdict": "exceeds_rcv_down",            // exceeds_rcv_up | exceeds_rcv_down | within_rcv | not_comparable
  "comparability": {"same_lab": true, "same_method": true, "same_unit": true}
}
```

**Phrasing templates (patient, T1):**

| Verdict | Patient copy | Clinician copy |
|:---|:---|:---|
| `exceeds_rcv_down` / `_up` | "This change is bigger than normal day-to-day variation." | "Δ −7.5% exceeds RCV (±6.9%, 95%)." |
| `within_rcv` | "This change is within normal day-to-day variation." | "Δ within RCV (±6.9%)." |
| `not_comparable` | "These results came from different labs, so small differences may not be meaningful." | "Not comparable: method/lab differs (HPLC → immunoassay)." |

> Patient copy **never** says "better", "worse", "improving" or "worsening" based on RCV alone — direction plus the lab's own flag is shown; judgement is the doctor's.

### LB-2 — Personal baseline (T1, clinician-reviewed wording)

- Requires ≥ 4 confirmed results for the analyte, same canonical unit, comparable methods.
- Baseline = median; spread = 1.4826 × MAD; "usual band" = median ± 2.5 × spread (robust to outliers).
- Patient copy: *"Different from your previous results"* (not "abnormal for you"). The lab's reference range remains the primary visual band; the personal band is an optional second layer in the clinician view.

### LB-3 — Trend & change-point description (T2)

| Points available | Method | Output |
|:---:|:---|:---|
| < 3 | none | "Not enough results yet to describe a trend." |
| 3–7 | Theil–Sen slope (per year, time-aware for irregular sampling) + Mann–Kendall test | `{"direction": "down", "slope_per_year": -1.1, "p": 0.04}` or "no clear trend" |
| ≥ 8 | + Bayesian online change-point detection (BOCPD) | change-point dates with posterior probability ≥ 0.8 |

- Patient-facing text uses only *descriptive* templates: "Your HbA1c results have gone down over the last 12 months." No extrapolation, no projection (forecasting is T3 — out of scope).
- Change-points are offered to the clinician alongside the medication timeline (Plan 03 CC-3) as *temporal associations*.

### LB-4 — Cross-lab / cross-method comparability (T1)

- Method is extracted per observation (Plan 01 DI-4 `method_cell`) and normalised (`HPLC`, `immunoassay`, `enzymatic`, `Jaffe`, …).
- Rules (seeded, clinician-reviewed): e.g. HbA1c methods should be NGSP-certified; creatinine Jaffe vs enzymatic can differ materially at low concentrations `[VERIFY rule set with clinical advisor]`.
- Chart treatment: points from different labs use distinct **marker shapes** (not only colour — WCAG 1.4.1); a method change draws a thin vertical "method changed" rule.
- Research track (needs data, T2): estimate inter-lab offsets from paired same-patient results within 7 days; never auto-correct values — only annotate.

### LB-5 — Derived metrics via validated equations (T2, clinician-only until G2)

All implemented in `ai/calc/derived.py`, 100% unit-tested against published worked examples, each result labelled with the equation name.

| Metric | Equation (summary) | Notes |
|:---|:---|:---|
| **eGFR — CKD-EPI 2021 (creatinine, race-free)** | 142 × min(S<sub>cr</sub>/κ, 1)<sup>α</sup> × max(S<sub>cr</sub>/κ, 1)<sup>−1.200</sup> × 0.9938<sup>age</sup> × 1.012 [if female]; κ = 0.7 F / 0.9 M; α = −0.241 F / −0.302 M | Requires IDMS-traceable creatinine; show "calculated" label; validity in Indian populations debated `[VERIFY]` |
| **Estimated average glucose (ADAG)** | eAG (mg/dL) = 28.7 × HbA1c(%) − 46.7 | Patient-friendly bridge between HbA1c and glucometer readings |
| **Non-HDL cholesterol** | Total cholesterol − HDL | Simple, robust |
| **UACR category (KDIGO)** | A1 < 30, A2 30–300, A3 > 300 mg/g | Categorisation only |
| **FIB-4** | (Age × AST) / (Platelets × √ALT) | Clinician-only; age caveats |

- **Never recompute** a value the lab printed (e.g. calculated LDL) — display the lab's value; derived metrics are only for values the lab did not report.
- If an input is missing, unit-incompatible, or outside the equation's validated range → metric is omitted with a reason, never estimated.

### LB-6 — Test-due reminders from doctor-set intervals (T1)

- A clinician (or the patient, explicitly) creates a **care plan**: `{analyte_or_panel, interval_days, set_by, starts_at}`. The app **suggests** intervals from a clinical-advisor-curated table but never sets them silently.
- Reminder job computes `next_due = last_observed_at + interval_days`; notifications respect quiet hours and the patient's channel choice.
- Copy: *"Dr. Rao asked you to repeat HbA1c every 3 months. Your last test was 4 Sep."*

### LB-7 — Panel completeness view (T2, clinician-only)

- Clinical-advisor-authored panel templates (e.g. "Type-2 diabetes — annual review") listing analytes and expected recency.
- Doctor view shows each analyte's **last verified date** and flags missing/overdue items. No recommendations about *why* a test is needed.

---

## 3. API Changes

| Method | Path | Description |
|:---|:---|:---|
| `GET` | `/analytics/series?analyte=&from=&to=` | **Extended:** adds `canonical_unit`, `original_unit`, `lab_id`, `method`, `ref_range_source`, and per-point `comparable_to_previous` |
| `GET` | `/analytics/significance?analyte=&a=&b=` | **New.** LB-1 contract above (`a`, `b` = observation IDs; defaults to the last two comparable results) |
| `GET` | `/analytics/trend?analyte=` | **New.** LB-3 descriptive output (+ change-points for clinicians) |
| `GET` | `/analytics/derived?metric=egfr&at=` | **New.** LB-5; `403` for patient role until G2 |
| `GET` | `/analytics/panel-status?template=` | **New.** LB-7, doctor role |
| `POST/GET/DELETE` | `/care-plans` | **New.** LB-6 |
| `GET` | `/reminders` | **New.** Patient's upcoming test reminders |

All endpoints pass `policy.py:can_read()` and write `access_events` with `action = 'analytics_read'`.

---

## 4. Data Model Additions

```sql
ALTER TABLE analyte_catalog
  ADD COLUMN cv_intra_source text,        -- citation + version
  ADD COLUMN rcv_method text DEFAULT 'symmetric' CHECK (rcv_method IN ('symmetric','lognormal'));

CREATE TABLE lab_analytical_cv (
  institution_id uuid, loinc_code text, method text,
  cv_analytical numeric NOT NULL, valid_from date, source text,
  PRIMARY KEY (institution_id, loinc_code, method, valid_from)
);

CREATE TABLE care_plans (
  id uuid PRIMARY KEY, patient_id uuid, target text,  -- loinc_code or panel template id
  interval_days int NOT NULL CHECK (interval_days BETWEEN 7 AND 730),
  set_by uuid NOT NULL, set_by_role text, starts_at date, ended_at date
);
```

---

## 5. UI Integration

| Surface | Change | Spec |
|:---|:---|:---|
| Patient `HeroTrajectory` | Add a single quiet significance line under the headline ("This change is bigger than normal day-to-day variation") with an "About this" disclosure; no new chips or KPI tiles | [Design 04 §4](../design/04-AI-Interaction-Patterns.md) |
| Compare view | Per-row Δ, direction arrow **and** text label, RCV verdict; non-comparable rows greyed with reason | Tech Spec CompareDrawer |
| Doctor one-pager | Significance chips, trend sentence, derived metrics block (labelled "calculated"), panel completeness list | [Plan 03](./03-Clinician-Copilot-and-Pre-Consult-Brief.md) |
| Chart | Marker shapes per lab; method-change rule; optional personal band (clinician) | [Design 03 §5.2](../design/03-Motion-and-Animated-Components-Plan.md) |

---

## 6. Work Breakdown

| # | Task | Est. | Depends | Tests |
|:---|:---|:---:|:---|:---|
| 2.1 | Curate CV<sub>I</sub> for the 150 catalog analytes with citations | 2 d | Plan 01 1.8; clinical advisor | Every value has a source row |
| 2.2 | `calc/rcv.py` (symmetric + log-normal) | 0.5 d | 2.1 | Published worked examples; property tests (symmetry, monotonicity in CVs) |
| 2.3 | Comparability resolver (lab, method, unit) | 1 d | Plan 01 | Matrix of same/different lab × method |
| 2.4 | `/analytics/significance` endpoint + policy + audit | 0.5 d | 2.2, 2.3 | Consent-matrix tests |
| 2.5 | `calc/trend.py` (Theil–Sen, Mann–Kendall, BOCPD) | 2 d | — | Synthetic series with known slopes/change-points |
| 2.6 | `calc/derived.py` (eGFR 2021, eAG, non-HDL, UACR, FIB-4) | 1 d | Plan 01 units | Published examples; boundary/missing-input tests |
| 2.7 | Phrase template catalogue (patient + clinician), reviewed | 1 d | Clinical advisor | Snapshot tests; banned-word lint ("worse", "better", "risk") on patient templates |
| 2.8 | Care plans + reminder job | 2 d | Notifications | Due-date maths; quiet hours |
| 2.9 | Panel templates + status endpoint | 1 d | Clinical advisor | Template schema validation |
| 2.10 | UI: significance line + explainer; compare view verdicts; chart markers | 2 d | Design plans | Playwright + axe; comprehension test |

**Hackathon+ slice (≈ 1.5 days):** 2.2 + 2.3 + 2.4 + significance line on the hero chart, using illustrative CVs on synthetic data and a visible "demo values" label.

---

## 7. Risks & Mitigations

| Risk | Mitigation |
|:---|:---|
| CV<sub>I</sub> values not representative of Indian populations | Cite source and version; clinical advisor review; show method in clinician view |
| Patients read "within normal variation" as "nothing to worry about" when values are far out of range | Out-of-range lab flag always shown first and visually dominant; RCV line is secondary |
| Derived metrics treated as diagnosis | Clinician-only until G2; labelled "calculated — interpret clinically" |
| Sparse data produces misleading trends | Hard minimums (§LB-3 table); "not enough results yet" state |

---

## 8. Definition of Done

- [ ] `ai/calc/` has 100% line coverage and passes all published-example tests.
- [ ] Every number in an analytics response is reproducible from stored observations + catalog version.
- [ ] Patient templates pass the banned-word lint and clinical advisor review.
- [ ] Hero chart, compare view and doctor one-pager display RCV verdicts with text labels (not colour alone).
