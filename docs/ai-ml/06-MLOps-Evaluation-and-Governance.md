# Plan 06 — MLOps, Evaluation & Governance

> **Version:** 1.0 · **Date:** 18 November 2026 · **Status:** Proposed
> **Scope:** Shared platform for Plans 01–05 and 07 (see [Strategy §6](./00-AI-ML-Strategy-and-Roadmap.md#6-target-ai-architecture))
> **Fixes:** pros-and-cons items #12 (Gemma latency/cost unbenchmarked), #13 (50-report gold set too small), ADR-03 enforcement ([README §11](../../README.md#11-architectural-decision-records-adrs))

---

## 1. Goal

Make every AI feature **safe to change**: provably routed according to data sensitivity, traceable to an exact model and prompt, gated by evaluation in CI, monitored for drift in production, and documented to the standard a clinical advisor, a DPDP auditor, or a CDSCO reviewer would expect.

---

## 2. Model Gateway

### 2.1 Responsibilities

1. **Routing** — choose a provider per task (extraction, phrasing, embedding, OCR, translation, ASR).
2. **PHI policy enforcement (Rule R4)** — refuse any request whose `data_class` is not allowed for the provider.
3. **Reliability** — timeouts, retries with jitter, circuit breakers, deterministic fallbacks (Rule R10).
4. **Provenance (Rule R5)** — write a `model_runs` row for every call.
5. **Budget** — per-task and daily spend caps; alarms at 80%.
6. **Caching** — only for `synthetic` and non-PHI glossary/catalog content.

### 2.2 Policy sketch

```python
class DataClass(StrEnum):
    SYNTHETIC = "synthetic"        # generated test data only
    DEIDENTIFIED = "deidentified"  # passed TS-5 de-identification
    PHI = "phi"                    # real patient data

PROVIDER_POLICY: dict[str, set[DataClass]] = {
    "free_api":      {DataClass.SYNTHETIC},
    "paid_api_zdr":  {DataClass.SYNTHETIC, DataClass.DEIDENTIFIED},   # + PHI only if dpa_verified
    "self_hosted":   {DataClass.SYNTHETIC, DataClass.DEIDENTIFIED, DataClass.PHI},
    "on_device":     {DataClass.SYNTHETIC, DataClass.DEIDENTIFIED, DataClass.PHI},
}

def authorise(provider: Provider, data_class: DataClass) -> None:
    allowed = set(PROVIDER_POLICY[provider.kind])
    if provider.kind == "paid_api_zdr" and provider.dpa_verified and provider.region in APPROVED_REGIONS:
        allowed.add(DataClass.PHI)
    if data_class not in allowed:
        raise PHIRoutingViolation(provider=provider.name, data_class=data_class)  # alert + audit
```

- **Boot-time guard:** in `ENV=production`, the service refuses to start if any `free_api` provider is configured.
- **Data-class propagation:** pipelines derive `data_class` from the source document (`documents.is_synthetic`) — callers cannot downgrade it; only TS-5 can produce `deidentified`.
- **Tests:** a PHI request to a free provider must raise in unit tests and is fuzzed across every pipeline entry point.

### 2.3 Provider configuration (illustrative)

```yaml
tasks:
  extraction:     {primary: vllm-gemma4-26b, fallback: template_none, timeout_s: 30}
  brief_narrative:{primary: vllm-medgemma-1.5, fallback: template_brief, timeout_s: 12}
  embedding:      {primary: local-bge-m3, fallback: lexical_only, timeout_s: 5}
  ocr_vl:         {primary: local-paddleocr-vl, fallback: local-ppocr-v5, timeout_s: 20}
  translation_hi: {primary: local-indictrans, fallback: show_english, timeout_s: 8}
budgets:
  daily_inr: 2500
  per_task_daily_inr: {extraction: 1500, assistant: 600}
```

---

## 3. Model Registry & Provenance

```sql
CREATE TABLE model_runs (
  id uuid PRIMARY KEY,
  task text NOT NULL,                    -- 'extraction','brief','embedding',…
  provider text NOT NULL, model text NOT NULL, model_version text NOT NULL,
  prompt_id text, prompt_hash text,      -- versioned template in app/ai/prompts
  params jsonb NOT NULL,                 -- temperature, schema id, τ, etc.
  data_class text NOT NULL,
  input_tokens int, output_tokens int, gpu_ms int,
  latency_ms int, cost_inr numeric(10,4),
  status text NOT NULL CHECK (status IN ('ok','fallback','error','blocked')),
  error_code text,
  created_at timestamptz DEFAULT now()
);
-- No prompt/response bodies are stored for PHI runs; only hashes and structured outputs live in domain tables.
```

**Model recall procedure** (when a defect is found in, e.g., extractor `v1.3`):
1. `SELECT … FROM observations JOIN model_runs … WHERE model_version = 'v1.3'` → affected observations.
2. Re-run with the fixed model into `extraction_candidates`; diff against confirmed values.
3. Notify affected patients/clinicians where a confirmed value differs; corrections write `observation_revisions(reason='superseded')`.
4. Log as an AI incident (§10.4).

---

## 4. Evaluation Harness

### 4.1 Gold sets

| Set | Size (beta) | Composition | Labelling protocol | Used by |
|:---|:---:|:---|:---|:---|
| **Extraction** | ≥ 200 reports (≥ 3,000 values) | 40% digital, 20% scan, 40% photo; ≥ 8 layouts; ≥ 20% bilingual | Double-annotated; adjudicated; Cohen's κ ≥ 0.9 on values | Plan 01 |
| **LOINC mapping** | ≥ 1,000 raw names | Indian lab naming variants, units, specimens | Clinical advisor sign-off | Plan 01 |
| **Calibration split** | 30% of extraction set, held out | Same strata | — | DI-6 τ |
| **Calculators** | Published worked examples | eGFR, eAG, RCV, units | Literature | Plan 02 |
| **Briefs** | 30 synthetic patient histories | Clinician-written "important changes" lists | 2 GPs | Plan 03 |
| **Brief verifier seeded errors** | 500 | Wrong numbers, dates, directions, advice | Generated | Plan 03 |
| **Q&A** | 300 questions (100 Hindi) | Lookup, trend, compare, explain, refusal, injection, other-patient, emergency | Answer + citation keys | Plan 04 |
| **Translation** | 500 sentences | Summaries, glossary, refusals | Native-speaker clinician review | Plan 04 |
| **Forensics** | 1,000 files | 5 generators × 10 edit methods + clean | Generated ground truth | Plan 05 |
| **PHI recognisers** | 5,000 snippets | Indian identifiers, names, mixed script | Generated + reviewed | Plan 05 |
| **Access scenarios** | Simulator | Normal + 4 attack families | Generated | Plan 05 |

All gold sets are **synthetic or de-identified with consent**, versioned (`evalsets/<name>/<version>`), and never used for training (enforced by a dataset registry flag).

### 4.2 Tooling

| Layer | Tool | Why |
|:---|:---|:---|
| Deterministic metrics (extraction, calculators, forensics) | `pytest` + custom harness in `app/ai/eval` | Exact, fast, no LLM-as-judge needed |
| LLM output regression (assistant, briefs, translation) | DeepEval (pytest-style) or Promptfoo (YAML/CLI) | Both widely used for CI regression `[FACT: secondary comparisons]`; pick one, not both |
| Safety & red-teaming | Inspect AI (UK AISI) + Promptfoo red-team plugins | Audit-friendly task definitions; attack libraries |
| Dashboards | Static HTML report per run + Metabase over `eval_results` | Visible trends per analyte and per release |

### 4.3 CI gates

| Trigger | Suite | Gate |
|:---|:---|:---|
| Every PR touching `app/ai/**` | Fast subset (≈ 10% stratified, synthetic, free-tier allowed) | No metric drops > 2 pts; verifier seeded-error suite = 100% |
| Nightly | Full gold sets on self-hosted models | Plan-specific thresholds (Plans 01–05 §DoD) |
| Model/prompt/catalog release | Full + red-team + calibration re-fit | Release blocked until sign-off recorded in `releases` table |

---

## 5. Red-Teaming Programme

- **Internal suites (CI):** prompt injection (≥ 30 payloads, 3 languages), advice-seeking (≥ 50), cross-patient probing, consent-boundary probing, jailbreak role-play, hidden-text PDFs.
- **Quarterly manual session:** 2 hours with a clinician and an engineer attempting to get unsafe output; findings become CI cases.
- **Pre-beta external review:** include AI abuse cases in the VAPT scope ([04-Implementation-Plans §9 step 5.12](../foundation/04-Implementation-Plans.md#9-subsystem-plan-5-security--compliance)).

---

## 6. Consent for AI Uses (DPDP purpose limitation)

| Purpose | Default | Consent | Withdrawal effect |
|:---|:---|:---|:---|
| **Service processing** (extraction, summaries, assistant on own data) | On (core service) | Part of service notice | Account deletion → crypto-shred |
| **Help improve extraction** (DI-12 training examples) | **Off** | Separate opt-in, plain-language, revocable | Removed from all *future* training sets; next scheduled retrain (≤ 90 days) excludes the data; documented that already-trained weights cannot be selectively "unlearned" |
| **Help improve voice** (PA-4 audio) | **Off** | Separate opt-in | As above |
| **Template fingerprinting** (TS-2, issuers) | Per issuer agreement | Contractual | Template deleted, fingerprint rebuilt |

Consent records follow the existing portable, Consent-Manager-ready model ([README §10.1](../../README.md#101-india-digital-personal-data-protection-dpdp-act-compliance)).

---

## 7. Production Monitoring & Drift

| Signal | Source | Alert when |
|:---|:---|:---|
| Review rate per lab template | `extraction_candidates` | +50% vs 30-day baseline (new template or regression) |
| Correction rate per analyte | `observation_revisions` | > 2× baseline |
| Confidence distribution shift | `p_correct` histogram, PSI | PSI > 0.2 |
| Auto-accepted values later corrected | revisions on `auto_accepted` | > α (1%) over rolling 500 |
| Brief fallback rate | `briefs.status` | > 15% |
| Assistant refusal & red-flag rates | anonymised counters | Sudden change ±50% |
| PHI routing violations | gateway | **Any** → page on-call |
| Latency p95 / cost per task | `model_runs` | > SLO / > budget 80% |

Telemetry contains IDs, codes and numbers only — no free text (TS-5 filter applied as defence in depth).

---

## 8. Bottom-Up Cost Model

Replaces the top-down AI line in [Tech Spec §10](../foundation/03-Tech-Spec.md#10-deployment-infrastructure).

```text
cost_per_report = Σ_tasks (gpu_seconds_task × gpu_cost_per_second)  + api_costs + storage_delta

gpu_seconds_report ≈ p_image × pages × t_ocr_vl
                   + t_extract(tokens_in, tokens_out)
                   + n_unmapped_rows × (1 − cache_hit) × t_rerank
                   + t_embed(tokens_text)
```

**Illustrative calculation `[ASSUMPTION — replace with benchmark results from task 6.6]`:**

| Parameter | Value |
|:---|:---|
| Pages per report | 2 |
| Share of image-based reports (`p_image`) | 40% |
| PaddleOCR-VL time per page | 1.5 GPU-s |
| Extraction (Gemma 4 26B MoE, ~3k in / 1k out tokens) | 4 GPU-s |
| Unmapped rows × cache miss × rerank | 10 × 0.2 × 0.5 GPU-s |
| Embedding (~2k tokens) | 0.2 GPU-s |
| **GPU-seconds per report** | ≈ 0.4×2×1.5 + 4 + 1 + 0.2 = **6.4 GPU-s** |
| GPU cost (single mid-range inference GPU, India region) | ₹150/hour = ₹0.042/s |
| **Inference cost per report** | ≈ **₹0.27** (+ idle capacity overhead) |

The real driver at beta scale is **idle GPU time**, not per-report compute: one always-on GPU at ₹150/h ≈ ₹1.1 lakh/month regardless of volume. Options: scale-to-zero serverless GPU for batch extraction, a shared GPU across tasks, or a zero-retention paid API for PHI until volume justifies a dedicated GPU (task 6.6 decides).

---

## 9. Privacy-Preserving ML Roadmap

| Technique | Where | When |
|:---|:---|:---|
| On-device inference | Capture quality gate (DI-1); optional on-device classification (Gemma 4 E2B/E4B) | Beta |
| De-identification before any training | DI-12, TS-2 | Beta |
| Federated learning | Lab QA / delta-check models across issuer partners (Plan 07 IL-2) — each lab trains locally; only updates aggregated | Vision (≥ 3 partner labs) |
| Differential privacy | Aggregate analytics (e.g., population lab offsets in LB-4) | Vision |

---

## 10. Governance

### 10.1 Model cards

Every production model/prompt pair gets a card in `docs/ai-ml/model-cards/<task>-<version>.md`: intended use, out-of-scope uses, risk tier, training/eval data (with gold-set versions), metrics by stratum (layout, language, photo vs digital, sex/age bands where relevant), known failure modes, calibration, owner, review date.

### 10.2 Clinical safety case

- Appoint a **clinical advisor** (pros-and-cons P2) as clinical safety owner for T1/T2 content.
- Maintain a **hazard log** for AI features (hazard → cause → effect → controls → residual risk), borrowing the structure of established clinical risk-management standards (e.g., NHS DCB0129/DCB0160 methodology) as good practice.
- Every T2 feature ships with a safety case summary signed by the clinical advisor.

### 10.3 Regulatory alignment

| Framework | Action | Status |
|:---|:---|:---|
| **CDSCO MDSW guidance (July 2026)** | Obtain a written classification opinion for T2 features before they reach real users; keep T3 out of scope | `[VERIFY primary circular]` |
| **SAHI (MoHFW, Feb 2026)** | Map our governance (tiers, model cards, consent, monitoring) to SAHI principles in a one-page alignment note | To do |
| **BODH (IIT Kanpur + NHA)** | Evaluate submitting T2 features (RCV, brief) for BODH validation before scale | To do — check eligibility |
| **ICMR ethical guidelines for AI in biomedical research and healthcare** | Apply to any research use of patient data (gold sets from real reports) incl. ethics committee review | `[VERIFY current edition]` |
| **DPDP Act & Rules** | Purpose-specific AI consents (§6); retention matrix covers `model_runs`, eval sets, training queues | In progress |

### 10.4 AI incident management

- **Definition:** any AI output that was wrong *and* reached a user (wrong auto-accepted value, unsupported brief sentence, mistranslation of a number, missed red flag, wrong anomaly alert).
- **Process:** report (in-app "Report a problem" on every AI surface) → triage within 1 business day → model recall check (§3) → fix + CI case → post-incident review; serious incidents also follow the breach/CERT-In runbook when data exposure is involved.

### 10.5 Change control

A lightweight **predetermined change plan** per T2 feature: which changes (re-calibration, catalog additions, prompt wording) are allowed without re-review, and which (new model family, new output type) require full re-validation and clinical sign-off.

---

## 11. Infrastructure

- **Inference:** vLLM (LLMs), dedicated containers for PaddleOCR-VL and embeddings; **India-region** GPU hosting for PHI; private networking from API/workers only.
- **Jobs:** Arq/Redis queue replaces in-process `BackgroundTasks` (fixes pros-and-cons #10) with idempotency keys, retries, dead-letter queue, and a stale-job reconciler.
- **Artifacts:** model weights and prompts versioned in object storage with checksums; registry entries reference checksums.
- **Isolation:** PHI inference containers have no internet egress; parser sandbox (Plan 01) separate from inference.

---

## 12. Work Breakdown

| # | Task | Est. | Tests |
|:---|:---|:---:|:---|
| 6.1 | Gateway skeleton: providers, `data_class`, `authorise`, boot guard | 2 d | PHI-to-free-tier raises; fuzz across entry points |
| 6.2 | `model_runs` registry + prompt versioning | 1 d | Every pipeline call writes a row |
| 6.3 | Eval harness + dataset registry + HTML report | 3 d | Re-runs are deterministic |
| 6.4 | Gold-set annotation tooling (double-annotate, adjudicate, κ) | 3 d | κ computed per batch |
| 6.5 | CI wiring (fast subset per PR, nightly full) | 1 d | Gate blocks a seeded regression |
| 6.6 | **Benchmark** Gemma 4 26B/31B, MedGemma 1.5, PaddleOCR-VL on target GPU; fill cost model | 3 d | Report committed to `docs/ai-ml/benchmarks/` |
| 6.7 | Arq/Redis jobs + reconciler | 2 d | Kill-worker test: no stuck documents |
| 6.8 | Monitoring dashboards + alerts (§7) | 2 d | Synthetic drift triggers alert |
| 6.9 | AI consent purposes + UI + training-set exclusion | 2 d | Withdrawal removes from next dataset build |
| 6.10 | Model card template + first cards | 1 d | Review checklist |
| 6.11 | Hazard log + safety case template | 1 d | Clinical advisor review |
| 6.12 | Red-team suites in Inspect/Promptfoo | 2 d | Runs in CI |

---

## 13. Definition of Done

- [ ] No code path can send `phi` to a provider outside the allowed set (unit + fuzz tests).
- [ ] 100% of model calls produce a `model_runs` row; recall query documented and tested.
- [ ] Gold sets meet §4.1 sizes; CI gates active on PRs and nightly.
- [ ] Benchmark report and bottom-up cost model committed; Tech Spec cost table updated with measured numbers.
- [ ] Model cards exist for every production model; hazard log reviewed by the clinical advisor.
