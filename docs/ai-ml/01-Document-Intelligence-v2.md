# Plan 01 — Document Intelligence v2

> **Version:** 1.0 · **Date:** 18 November 2026 · **Status:** Proposed
> **Capabilities:** DI-1 … DI-13 (see [Strategy §4.1](./00-AI-ML-Strategy-and-Roadmap.md#41-document-intelligence-v2--plan-01))
> **Replaces/extends:** the 10-stage pipeline in [Tech Spec §8.1](../foundation/03-Tech-Spec.md#81-document-intelligence-pipeline-10-stages) and Subsystem Plan 2 steps 2.4–2.11 in [04-Implementation-Plans.md](../foundation/04-Implementation-Plans.md#6-subsystem-plan-2-records--ai-intelligence)
> **Depends on:** [Plan 06](./06-MLOps-Evaluation-and-Governance.md) (gateway, registry, eval harness)

---

## 1. Goal

Turn a lab report or prescription — digital PDF, scan, or phone photo, English or bilingual — into **validated, unit-normalised, LOINC-coded observations with calibrated confidence and pixel-exact provenance**, while sending as few values as possible to human review and *never* auto-accepting a wrong value above a measured error budget.

### 1.1 Success metrics

| Metric | MVP baseline | Beta target | How measured |
|:---|:---|:---|:---|
| Field accuracy (value + unit + analyte), digital PDFs | measured, not claimed | ≥ 97% | Gold set, per analyte |
| Field accuracy, phone photos | measured | ≥ 88% | Gold set, photo stratum |
| **Error rate among auto-accepted values** | n/a | **≤ 1%** (conformal guarantee at 90% confidence) | Held-out calibration split |
| Human review rate (share of values needing a tap) | ~100% of flagged | ≤ 15% digital, ≤ 35% photo | Production telemetry |
| LOINC mapping top-1 accuracy (top 150 analytes) | n/a | ≥ 95% | Mapping gold set |
| Upload → reviewable values p50 | < 45 s | < 20 s digital, < 40 s photo | `model_runs` latency |
| Inference cost per report | n/a | ≤ ₹2 `[ASSUMPTION]` | `model_runs.cost_inr` |

---

## 2. Pipeline v2

```mermaid
flowchart TD
    A["DI-1 Capture quality gate\n(on-device, before upload)"] --> B["Upload + client SHA-256\n+ AES-256-GCM (unchanged)"]
    B --> C["Sandboxed parser worker\n(page/size limits, no network)"]
    C --> D["DI-11 Duplicate check\nSHA-256 · pHash · value fingerprint"]
    D --> E["DI-2 Document type classifier"]
    E -->|lab report| F["DI-3 Layout IR\npdfplumber (digital) or PaddleOCR-VL (image)"]
    E -->|prescription| F2["DI-13 Rx parser"]
    E -->|other / non-medical| X["Store as unstructured\nor reject"]
    F --> G["DI-4 Pointer-based extraction\n(LLM cites cell IDs, JSON-schema constrained)"]
    G --> H["DI-5 Crop re-read\n(second OCR engine on each value cell)"]
    H --> I["DI-7 LOINC normalisation\n+ DI-8 UCUM units\n+ DI-9 reference ranges"]
    I --> J["Validation rules\nplausibility · decimal shift · flag agreement"]
    J --> K["DI-10 Identity consistency"]
    K --> L["DI-6 Calibrated confidence\n+ conformal threshold τ"]
    L -->|p ≥ τ and no rule hits| M["Auto-accept\n(still visible, still editable)"]
    L -->|p < τ or rule hit| N["Review queue\nwith reason codes"]
    M --> O["Patient confirms report"]
    N --> O
    O --> P["Persist observations + revisions\n+ model_run provenance"]
    P --> Q["Downstream: trends · brief · embed · anchor"]
    O -.corrections (consented).-> R["DI-12 Active learning queue"]
```

### 2.1 Key design decision — pointer-based extraction

In v1 the LLM returns `{name, value, unit, bbox}` directly. That lets a model **invent** a bbox or a value. In v2:

1. The layout stage produces an **intermediate representation (IR)** where every text cell has a stable ID, its text, its bbox and OCR confidence.
2. The LLM returns **cell references**, not values: `{"analyte_cell": "p1.t0.r4.c0", "value_cell": "p1.t0.r4.c1", "unit_cell": "p1.t0.r4.c2", "range_cell": "p1.t0.r4.c3"}`.
3. Values are then **read deterministically** from the referenced cells and parsed by code.
4. Any observation whose referenced cells don't exist, or whose parsed value is empty, is dropped.

This structurally eliminates hallucinated values and bboxes (the "hallucinated analyte" failure mode in the [Error Handling Matrix](../foundation/04-Implementation-Plans.md#error-handling-matrix)) and makes provenance exact by construction.

---

## 3. Data Model

```sql
-- Canonical analyte knowledge (seeded, curated, versioned)
CREATE TABLE analyte_catalog (
  loinc_code        text PRIMARY KEY,           -- e.g. '4548-4' (HbA1c)
  display_name      text NOT NULL,
  synonyms          text[] NOT NULL DEFAULT '{}',  -- incl. Indian variants: 'GHb', 'Glycosylated Hb'
  ucum_unit         text NOT NULL,              -- canonical unit, e.g. '%'
  alt_units         jsonb NOT NULL DEFAULT '{}', -- {"mmol/mol": {"factor": ..., "offset": ...}}
  plaus_low         numeric, plaus_high numeric, -- physiologic plausibility (not reference range)
  cv_intra          numeric,                    -- within-subject biological variation % (Plan 02)
  cv_analytical     numeric,                    -- default analytical CV % (overridable per lab)
  specimen          text,                       -- blood, serum, urine…
  catalog_version   int NOT NULL,
  embedding         halfvec(1024)               -- BGE-M3 of name + synonyms (DI-7)
);

-- Per-lab, per-method reference ranges (DI-9)
CREATE TABLE lab_reference_ranges (
  id              uuid PRIMARY KEY,
  institution_id  uuid REFERENCES institutions(id),
  loinc_code      text REFERENCES analyte_catalog(loinc_code),
  method          text,                          -- 'HPLC', 'immunoturbidimetry'…
  sex             text CHECK (sex IN ('F','M','any')),
  age_min_years   numeric, age_max_years numeric,
  ref_low numeric, ref_high numeric, unit text,
  source          text CHECK (source IN ('printed','lab_supplied','curated')),
  first_seen_doc  uuid REFERENCES documents(id)
);

-- Learned mapping cache: once confirmed, (lab, raw name, unit) maps deterministically
CREATE TABLE analyte_mappings (
  institution_id  uuid, raw_name_norm text, raw_unit_norm text,
  loinc_code      text REFERENCES analyte_catalog(loinc_code),
  confirmed_by    uuid, confirmed_at timestamptz,
  PRIMARY KEY (institution_id, raw_name_norm, raw_unit_norm)
);

-- Pre-confirmation candidates (one per extracted value)
CREATE TABLE extraction_candidates (
  id                uuid PRIMARY KEY,
  document_id       uuid REFERENCES documents(id),
  model_run_id      uuid REFERENCES model_runs(id),
  loinc_code        text, raw_name text, value_num numeric, value_text text,
  unit_raw text, unit_ucum text, ref_low numeric, ref_high numeric, lab_flag text,
  page int, bbox jsonb, cell_refs jsonb,
  ocr_conf numeric, crop_agree boolean, p_correct numeric,  -- calibrated probability
  review_reasons text[] NOT NULL DEFAULT '{}',
  status text CHECK (status IN ('auto_accepted','needs_review','accepted','corrected','rejected')),
  created_at timestamptz DEFAULT now()
);

-- Fixes pros-and-cons gap: original vs corrected values
CREATE TABLE observation_revisions (
  id               bigserial PRIMARY KEY,
  observation_id   uuid REFERENCES observations(id),
  revision         int NOT NULL,
  value_num numeric, value_text text, unit text,
  reason           text CHECK (reason IN ('extracted','user_corrected','issuer_corrected','superseded')),
  actor_id         uuid, model_run_id uuid, created_at timestamptz DEFAULT now()
);

-- observations: add the fields the ERD was missing
ALTER TABLE observations
  ADD COLUMN observed_at timestamptz NOT NULL,      -- from report/collection date
  ADD COLUMN method text,
  ADD COLUMN candidate_id uuid REFERENCES extraction_candidates(id),
  ADD COLUMN model_run_id uuid REFERENCES model_runs(id);
CREATE INDEX ON observations (patient_id, analyte_code, observed_at);
```

### 3.1 Review reason codes

| Code | Fires when | UI copy (patient) |
|:---|:---|:---|
| `LOW_CONFIDENCE` | `p_correct < τ` | "Please check this number against your report." |
| `CROP_DISAGREE` | Second OCR engine reads a different value | "We read this two ways. Which is right?" |
| `DECIMAL_SHIFT` | Value ≈ 10× or 0.1× the previous result *and* the shifted value is plausible | "This is very different from last time. Is the decimal point right?" |
| `IMPLAUSIBLE` | Outside `plaus_low…plaus_high` | "This number looks unusual. Please check it." |
| `UNIT_UNKNOWN` / `UNIT_MISMATCH` | Unit not mappable, or unusual for analyte | "Which unit is printed next to this value?" |
| `LOINC_UNCERTAIN` | Mapping confidence below threshold | "Which test is this?" (pick list) |
| `FLAG_DISAGREE` | Lab's printed H/L flag disagrees with computed flag | Shown to clinician only; patient sees the lab's own flag |
| `IDENTITY_MISMATCH` | Name/age/sex on report inconsistent with profile | "This report may belong to someone else." (blocks confirm until acknowledged) |
| `DUPLICATE_SUSPECTED` | Near-duplicate of an existing report | "You may have added this report already." |

---

## 4. Capability Designs

### DI-1 — On-device capture quality gate (T0)

- **Where:** browser camera capture (`<input type="file" accept="image/*" capture="environment">` → canvas) now; React Native later.
- **Checks (all local, ~20 ms on mid-range Android):**
  - Blur: variance of Laplacian on a 512-px downscale; threshold tuned on the synthetic photo set.
  - Glare: % of pixels with luminance > 250 in connected regions > 2% of area.
  - Framing/skew: document quad detection (edge + contour); reject if < 60% of frame or angle > 15°.
  - Darkness: mean luminance < 60.
- **UX:** non-blocking coaching ("Move away from the window light"), with "Use anyway" — see [Design Plan 03 §5.3](../design/03-Motion-and-Animated-Components-Plan.md).
- **Upgrade path:** a tiny CNN (MobileNet-class, int8) or Gemma 4 E2B on-device for "is this a medical document?" before upload `[ASSUMPTION: benchmark on target devices]`.

### DI-2 — Document type classifier (T0)

- **Classes:** `lab_report`, `prescription`, `discharge_summary`, `imaging_report`, `vaccination`, `bill_invoice`, `insurance`, `other_medical`, `non_medical`.
- **v0 (hackathon):** zero-shot VLM call with an enum-constrained schema on page 1 thumbnail + first 1,000 chars of text.
- **v1 (beta):** distil into a cheap classifier — text TF-IDF + logistic regression ensembled with image-embedding (SigLIP-class) logistic regression; VLM only when ensemble confidence < 0.8.
- **Eval:** macro-F1 ≥ 0.95 on 500 labelled docs; `non_medical` recall ≥ 0.98 (protects storage and users).

### DI-3 — Layout IR (T0)

```python
@dataclass
class Cell:   id: str; text: str; bbox: tuple[float,float,float,float]; conf: float
@dataclass
class Table:  id: str; rows: list[list[Cell]]; header_row: int | None
@dataclass
class Block:  id: str; kind: Literal["text","table","header","footer","signature","stamp"]; bbox: ...; cells: list[Cell]
@dataclass
class Page:   number: int; width: float; height: float; blocks: list[Block]; image_ref: str  # encrypted render cache
@dataclass
class LayoutDoc: pages: list[Page]; source: Literal["text_layer","ocr_vl"]; engine_version: str
```

- **Digital PDFs:** `pdfplumber` words + table finder; fall back to `pypdfium2` for rendering. Text-layer sufficiency check: ≥ 200 printable chars/page *and* ≥ 1 numeric token per expected table row.
- **Images/scans:** PaddleOCR-VL (0.9B) self-hosted → blocks/tables in reading order with bboxes; PP-OCRv5 recogniser kept as the second engine for DI-5.
- **Bilingual headers:** keep Devanagari/other scripts verbatim in `Cell.text`; analyte matching handles transliteration (DI-7).
- **Sandboxing:** parsers run in a separate worker container with no network, read-only FS, CPU/memory/time limits, max 20 pages, max 15 MB (fixes [pros-and-cons §3.5 #11](../foundation/pros-and-cons.md#35-technical-inconsistencies-and-defects-p0p1)).

### DI-4 — Pointer-based, schema-constrained extraction (T1)

- **Model:** Gemma 4 26B MoE via vLLM structured outputs (JSON schema), temperature 0, max one repair retry. Free-tier VLM on synthetic data in hackathon.
- **Prompt input:** the IR serialised as compact table text with cell IDs — *never* raw PDF bytes; untrusted text fenced and labelled (see Plan 05 TS-4).
- **Output schema (excerpt):**

```json
{
  "type": "object",
  "properties": {
    "report_date_cell": {"type": ["string","null"]},
    "lab_name_cell":    {"type": ["string","null"]},
    "patient_name_cell":{"type": ["string","null"]},
    "rows": {"type": "array", "items": {
      "type": "object",
      "required": ["analyte_cell","value_cell"],
      "properties": {
        "analyte_cell": {"type": "string", "pattern": "^p\\d+\\.[a-z]\\d+\\.r\\d+\\.c\\d+$"},
        "value_cell":   {"type": "string"},
        "unit_cell":    {"type": ["string","null"]},
        "range_cell":   {"type": ["string","null"]},
        "flag_cell":    {"type": ["string","null"]},
        "method_cell":  {"type": ["string","null"]}
      }}}
  },
  "required": ["rows"]
}
```

- **Deterministic post-processing:** numeric parser handles `7.4`, `7,4`, `< 0.5`, `>1000`, `1.2 x 10^3`, `Negative/Trace/+`; ranges parsed by a small grammar (`70 - 100`, `< 5.7`, `M: 0.7-1.3 F: 0.6-1.1`, `Desirable < 200`).

### DI-5 — Crop re-read verification (T0)

1. Render the value cell's bbox at 300 DPI with 4-px padding (from the encrypted render cache, in-memory only).
2. Run the second engine (PP-OCRv5 recogniser; Tesseract 5 as tertiary for clean scans).
3. Normalise both readings; `crop_agree = parse(a) == parse(b)`.
4. For digital PDFs with a text layer, the "second read" is the raw text-layer string vs. a rendered-image OCR — this also detects **text-layer/visual mismatch**, a forensic signal passed to Plan 05 TS-1.

### DI-6 — Calibrated confidence + conformal threshold (T0)

- **Features per candidate:** OCR conf (both engines), `crop_agree`, LLM token logprob of the chosen cell ref (when available), validation-rule hits, plausibility z-score vs. catalog, `analyte_mappings` hit (seen before for this lab), template familiarity (Plan 05 TS-2), page quality from DI-1.
- **Model:** gradient-boosted trees (LightGBM) predicting `is_correct`; **isotonic calibration** on a held-out split → `p_correct`.
- **Conformal auto-accept:** on the calibration split, choose the smallest threshold τ such that, among candidates with `p_correct ≥ τ` and no rule hits, the empirical error rate's upper confidence bound (Clopper–Pearson, 90%) is ≤ α = 1%. Re-fit τ every model or catalog release; τ is stored in `model_runs.params` and shown on the internal accuracy dashboard.
- **Never auto-accept:** any value with `IDENTITY_MISMATCH`, `DECIMAL_SHIFT`, `IMPLAUSIBLE`, or a critical-range lab flag — these always need a human tap regardless of `p_correct`.

### DI-7 — LOINC normalisation with Indian lexicon (T0)

```mermaid
flowchart LR
    R["raw_name + unit + specimen + method"] --> C{"analyte_mappings\ncache hit?"}
    C -- yes --> DONE["loinc_code (deterministic)"]
    C -- no --> L["Lexical: trigram + tsvector\nover display_name + synonyms"]
    C -- no --> E["Semantic: BGE-M3 cosine\nover analyte_catalog.embedding"]
    L --> U["Union top-10 candidates"]
    E --> U
    U --> F["Feature filter:\nunit compatibility · specimen · value plausibility"]
    F --> K["LLM rerank — must choose\none candidate ID or 'unknown'"]
    K --> S{"score ≥ 0.9?"}
    S -- yes --> DONE
    S -- no --> Q["Human mapping queue\n(admin / lab onboarding)"]
    Q --> CACHE["write analyte_mappings"]
```

- **Seed catalog:** top ~150 analytes across CBC, LFT, KFT/RFT, lipid profile, thyroid profile, diabetes panel, urine routine, electrolytes, vitamins (D, B12), iron studies, HbA1c, UACR.
- **Indian synonym lexicon (examples):** `FBS`/`FBG`/`Glucose Fasting`/`Fasting Plasma Glucose` → 1558-6; `PPBS`/`Post Prandial Blood Sugar` → 1521-0 (verify); `Sr. Creatinine`/`S. Creatinine` → 2160-0; `S. TSH`/`TSH 3rd Gen` → 3016-3; `GHb`/`Glycosylated Haemoglobin` → 4548-4. `[VERIFY every code against the LOINC release used; LOINC is free under Regenstrief licence terms]`
- **Approach basis:** hybrid retrieval + constrained LLM reasoning reported 81–90% accuracy (LabBridge, JMIR 2026); hybrid BM25 + embeddings strongly outperformed embedding-only retrieval for unit/test harmonisation (arXiv 2505.00810) `[FACT]`. Our cache makes repeat mappings 100% deterministic.

### DI-8 — Units: UCUM + deterministic conversion (T0)

- Unit string normaliser (`mg/dl`, `mg %`, `mg/100ml` → `mg/dL`; `umol/l`, `µmol/L` → `umol/L`).
- Conversions **only** via per-analyte factors in `analyte_catalog.alt_units` (e.g. glucose mg/dL ↔ mmol/L uses molar mass; HbA1c % ↔ mmol/mol uses the IFCC master equation). No LLM involvement (Rule R1).
- Charts and comparisons always convert to the canonical UCUM unit and label the original unit in the tooltip; incompatible units are flagged, never mixed (PRD acceptance criterion).

### DI-9 — Reference ranges (T1)

- Parse printed ranges per row; persist to `lab_reference_ranges` keyed by lab + method + sex + age band the first time they are seen.
- Compute flags in code from the printed range; compare with the lab's printed flag → `FLAG_DISAGREE` (clinician-visible only).
- The trend chart band uses the **same lab's** range where available, otherwise a curated default with a "general range" label.

### DI-10 — Identity consistency (T0)

- Extract patient name / age / sex cells (DI-4) — **never persisted, never logged**; compared in memory.
- Name similarity: transliterate Indic scripts to Latin (AI4Bharat IndicXlit or `indic_transliteration`), then max(Jaro–Winkler, Double-Metaphone match) over token permutations (handles "Sharma Asha", initials "A. Sharma").
- Age: report age vs. profile DOB at report date (±1 year). Sex: exact match when both present.
- Outcome: `IDENTITY_MISMATCH` review reason requiring explicit acknowledgement ("This is mine" / "This is a family member's" → offers family profile when that feature exists).

### DI-11 — Near-duplicate detection (T0)

- Exact: SHA-256 of bytes (already computed).
- Visual: 64-bit pHash per page; Hamming ≤ 8 on ≥ 80% of pages.
- Semantic: value fingerprint = set of `(loinc, value_canonical, unit)` + report date + lab; Jaccard ≥ 0.9.
- Outcome: suggest merge; the earliest **anchored** document remains canonical.

### DI-12 — Correction-driven active learning (T0, consent-gated)

- Every correction writes `observation_revisions` (reason `user_corrected`).
- If (and only if) the patient has granted the separate **"help improve extraction"** consent (Plan 06 §6), a de-identified training example `(cell crop image, IR context, corrected value)` is queued; crops are run through TS-5 redaction.
- Prioritisation: uncertainty sampling × template novelty; annotators confirm before the example enters a training set.
- Cadence: **re-calibrate DI-6 monthly** (cheap); **LoRA adapter on the extractor quarterly** (expensive), only if the gold set improves without regression.

### DI-13 — Prescription parsing (T1)

- **Scope v1:** printed/typed prescriptions only. Handwritten = research track on synthetic data; never auto-accepted.
- **Fields:** drug (brand), strength, form, dose, frequency, duration, route, instructions, prescriber, date.
- **Indian frequency notation parser (deterministic):** `1-0-1`, `1-1-1`, `0-0-1`, `OD`, `BD`, `TDS`, `QID`, `HS`, `SOS`, `AC/PC`.
- **Brand → generic normalisation:** lookup against a curated drug dictionary `[VERIFY source and licence: CDSCO/NPPA public lists, Jan Aushadhi product list, or a licensed commercial database]`; fuzzy + embedding match with LLM rerank constrained to dictionary entries.
- **Use:** feeds the clinician medication timeline (Plan 03 CC-3). **Never** used for dosing advice, interaction warnings, or reminders without explicit patient setup.

---

## 5. API Changes

| Method | Path | Change |
|:---|:---|:---|
| `GET` | `/documents/{id}/events` | **New.** Server-Sent Events stream of real pipeline stages (`encrypting`, `reading`, `checking_values`, `needs_review`, `ready`) — replaces timer-based progress in the prototype `ReportDropzone` |
| `GET` | `/documents/{id}/extraction` | Now returns `candidates[]` with `p_correct`, `review_reasons[]`, `cell_refs`, `bbox`, and the `model_run_id` |
| `POST` | `/documents/{id}/candidates/{cid}/resolve` | **New.** `{action: "accept"|"correct"|"reject", value?, unit?, loinc_code?}` — writes `observation_revisions` |
| `POST` | `/documents/{id}/confirm` | Unchanged contract; now rejected with `409` while any blocking reason (`IDENTITY_MISMATCH`, critical values) is unresolved |
| `POST` | `/documents/{id}/reprocess` | **New (admin/patient).** Re-runs extraction with the current model; old observations superseded, revisions retained |
| `GET` | `/admin/mapping-queue` · `POST /admin/analyte-mappings` | **New.** Human LOINC mapping queue |

---

## 6. Work Breakdown

| # | Task | Deliverable | Est. | Depends | Tests |
|:---|:---|:---|:---:|:---|:---|
| 1.1 | Synthetic report generator v2: layouts × fonts × bilingual headers × photo degradations (blur, glare, skew, JPEG) | `tools/synth/` + 300 synthetic reports with ground-truth JSON | 3 d | — | Schema validation of ground truth |
| 1.2 | Layout IR dataclasses + `pdfplumber` adapter | `ai/pipelines/document_intel/layout.py` | 1 d | — | Golden IR snapshots for 10 PDFs |
| 1.3 | PaddleOCR-VL adapter (self-hosted container) | `providers/local_ocr.py` | 2 d | Plan 06 gateway | IR parity on rendered digital PDFs |
| 1.4 | Parser sandbox worker (no network, limits) | Worker image + resource limits | 1.5 d | — | Malformed/zip-bomb PDF fixtures fail safely |
| 1.5 | Document type classifier v0 (zero-shot) | `classify.py` | 0.5 d | 1.3 | Macro-F1 on 100 synthetic docs |
| 1.6 | Pointer-based extraction + JSON schema + repair retry | `extract.py`, schemas per doc type | 2 d | 1.2, 1.3 | Hallucinated cell refs are dropped |
| 1.7 | Numeric & range grammar | `parse_values.py` | 1 d | — | 200 table-driven cases |
| 1.8 | `analyte_catalog` seed (150 analytes) + Indian lexicon | Migration + YAML source | 3 d | Clinical advisor review | Every code verified against LOINC release |
| 1.9 | LOINC hybrid retrieval + rerank + cache | `normalise.py` | 2 d | 1.8, Plan 06 embeddings | Mapping gold set ≥ 95% top-1 |
| 1.10 | UCUM normaliser + conversions | `ai/calc/units.py` | 1 d | 1.8 | Round-trip conversion tests per analyte |
| 1.11 | Reference range persistence + flag computation | `ranges.py` | 1 d | 1.7 | Sex/age band selection tests |
| 1.12 | Crop re-read (second engine) | `verify_crop.py` | 1.5 d | 1.3 | Seeded decimal errors are caught |
| 1.13 | Validation rules incl. decimal-shift | `rules.py` | 1 d | 1.10 | Rule-by-rule fixtures |
| 1.14 | Identity consistency (transliteration-aware) | `identity.py` | 1.5 d | 1.6 | Hindi/English name pairs; no PHI in logs (log-capture test) |
| 1.15 | Near-duplicate detection | `dedupe.py` | 1 d | 1.6 | Photo-vs-PDF of same report detected |
| 1.16 | Confidence model + isotonic + conformal τ | `confidence.py`, notebook → script | 3 d | 1.12, 1.13, gold set | Coverage test on held-out split |
| 1.17 | SSE pipeline events | `/documents/{id}/events` | 1 d | — | Event order contract test |
| 1.18 | Review UI v2 (split view, reason codes, crop viewer) | Frontend — see [Design 04](../design/04-AI-Interaction-Patterns.md) | 3 d | 1.17 | Playwright: keyboard-only review |
| 1.19 | Prescription parser v1 (printed) + frequency grammar | `rx.py` | 3 d | 1.6 | 100 synthetic Rx; notation table tests |
| 1.20 | Active-learning queue (consent-gated) | `feedback.py` + admin labelling view | 2 d | Plan 06 §6, TS-5 | Without consent → nothing queued |

**Total:** ≈ 36 engineering days (solo, ~10–12 weeks at 15–20 h/week).

---

## 7. Evaluation Plan

- **Gold set (Plan 06 §4):** ≥ 200 reports for beta, stratified: digital PDF 40% · flatbed scan 20% · phone photo 40%; ≥ 8 lab layouts; ≥ 20% bilingual headers; include ≥ 20 prescriptions.
- **Per-analyte metrics:** exact match (value, unit, LOINC), bbox IoU ≥ 0.5, review rate, auto-accepted error rate with Clopper–Pearson bound.
- **CI gates:** fail the build if any of: overall field accuracy drops > 1 pt; any top-20 analyte drops > 3 pts; auto-accepted error upper bound > 1%; p95 latency regresses > 20%.
- **Adversarial fixtures:** prompt-injection text inside report cells (Plan 05 TS-4), rotated pages, duplicate tables, reports for a different patient.

---

## 8. Risks & Mitigations

| Risk | Mitigation |
|:---|:---|
| Self-hosted GPU cost dominates | Benchmark Gemma 4 26B MoE (low active params) vs. smaller models; batch extraction; text-layer path avoids the VLM for most digital PDFs |
| Calibration drift for new lab templates | Template-familiarity feature; per-template review-rate monitor (Plan 06 §7); τ re-fit per release |
| LOINC ambiguity (e.g. serum vs plasma glucose) | Specimen/method features; `unknown` is a valid answer; human queue |
| Over-review fatigue | Track review rate per user; tune α only with clinical advisor approval; batch "all look right" confirm for high-confidence pages |
| Transliteration false mismatches | Acknowledge flow, not block-forever; measure false-positive rate on name-pair set |

---

## 9. Definition of Done

- [ ] Pipeline v2 runs end-to-end on all 300 synthetic reports with no unhandled exceptions.
- [ ] Every persisted observation has `observed_at`, `model_run_id`, `candidate_id`, and ≥ 1 revision row.
- [ ] Gold-set dashboard shows per-analyte accuracy and the current τ with its error bound.
- [ ] CI blocks merges on the §7 gates.
- [ ] No PHI appears in application logs (automated log-capture test passes).
- [ ] Review UI is fully keyboard-operable and passes axe-core with zero serious violations.
