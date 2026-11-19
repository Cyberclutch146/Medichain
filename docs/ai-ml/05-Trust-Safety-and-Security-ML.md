# Plan 05 — Trust, Safety & Security ML

> **Version:** 1.0 · **Date:** 18 November 2026 · **Status:** Proposed
> **Capabilities:** TS-1 … TS-5 (see [Strategy §4.5](./00-AI-ML-Strategy-and-Roadmap.md#45-trust-safety--security-ml--plan-05))
> **Extends:** Threat model ([Deep Analysis §7.2](../foundation/01-Deep-Analysis.md#72-top-threats)), Subsystem Plan 5 ([04-Implementation-Plans.md](../foundation/04-Implementation-Plans.md#9-subsystem-plan-5-security--compliance)), verification UX ([Design-context.md §4](../foundation/Design-context.md#4-what-stays-hidden-under-the-hood))
> **Depends on:** [Plan 01](./01-Document-Intelligence-v2.md) (Layout IR, crop re-read), [Plan 06](./06-MLOps-Evaluation-and-Governance.md)

---

## 1. Goal

MediChain's core promise is trust. Hash anchoring proves a file is *unchanged since registration*; issuer signatures prove *origin*. This plan adds ML and forensic layers for everything those two cannot cover:

- **Unsigned uploads** — the majority of documents until labs adopt signing. Was this PDF edited *before* it was uploaded? (TS-1, TS-2)
- **Insider and account misuse** — a legitimately consented doctor account behaving abnormally. (TS-3)
- **Hostile documents** — PDFs that try to manipulate the assistant. (TS-4)
- **Privacy in our own pipelines** — logs, analytics and training data must not carry PHI. (TS-5)

> [!IMPORTANT]
> **Rule R7 — signals, not verdicts.** No model in this plan ever labels a document "fake" or a person "malicious". Outputs are evidence-backed *signals* shown with careful language, and every consequential action (revocation, account suspension) is taken by a human.

---

## 2. Trust Ladder (how signals combine in the UI)

| Level | Condition | Patient-facing label | Receipt drawer detail |
|:---:|:---|:---|:---|
| 4 | Issuer EIP-712 / PAdES signature valid **and** commitment anchored | ✓ **Verified from City Diagnostics** | Signer, registry entry, tx, block time |
| 3 | Anchored at upload, no signature, **no** forensic cautions | ✓ **Unchanged since you added it** | Anchor tx, "origin not confirmed by issuer" |
| 2 | Anchored, no signature, **caution** signals present | ⚠ **Unchanged since you added it · Edited before upload?** | Each signal with plain explanation |
| 1 | Not yet anchored (pending) | ◷ **Being sealed** | Pending state |
| 0 | Hash mismatch on verification | ✕ **Doesn't match the sealed copy** | Expected vs computed fingerprint |

This replaces the single "Verified Authentic" badge in the prototype, which over-claims origin for unsigned uploads — exactly the "users accept hash-only as authenticity" risk in [PRD §11](../foundation/02-PRD.md#11-dependencies-risks--assumptions). Visual spec: [Design 02 §5 (SealBadge v2)](../design/02-Design-System-v2-Implementation-Plan.md).

---

## 3. TS-1 — PDF & Image Structural Forensics (T0) — 🟢 Hackathon+

### 3.1 Signal catalogue

| Code | Detection | Severity | Notes / false-positive sources |
|:---|:---|:---:|:---|
| `INCREMENTAL_UPDATE` | > 1 `startxref`/xref section (pikepdf / raw scan) | caution | Legitimate for signed PDFs — suppressed when a valid signature's `/ByteRange` covers the final revision |
| `EDITOR_PRODUCER` | `/Producer` or XMP `CreatorTool` matches an editor list (online PDF editors, desktop editors) | caution | Some labs export via generic tools — whitelist per issuer (TS-2) |
| `MODDATE_GAP` | `ModDate − CreationDate` > 10 min | info | Common after benign re-saves |
| `XMP_EDIT_HISTORY` | `xmpMM:History` contains `saved`/`edited` actions after creation | caution | — |
| `FONT_ANOMALY` | A value cell's font name/size differs from ≥ 80% of sibling cells in the same column | **strong** | Classic sign of a single edited number |
| `OVERLAY_OBJECT` | Filled rectangle (white or background colour) drawn over existing text, or `FreeText` annotation over a value cell | **strong** | — |
| `TEXT_VISUAL_MISMATCH` | Text-layer string ≠ OCR of the rendered region (from Plan 01 DI-5) | **strong** | Rare OCR errors — require numeric disagreement, not whitespace |
| `HIDDEN_TEXT` | Text with render mode 3, zero-size font, or colour equal to background | caution | Also a prompt-injection vector (TS-4) |
| `SIGNATURE_INVALID` | PAdES signature present but invalid or not covering the whole document (pyHanko) | **strong** | — |
| `IMAGE_EDITOR_EXIF` | Image EXIF `Software` indicates an editor | caution | Phone galleries may add benign tags |
| `JPEG_DOUBLE_COMPRESSION` | Quantisation-table / DCT histogram analysis | info | Weak alone; screenshots and messaging apps recompress |

### 3.2 Aggregation & copy

- Any `strong` → Level 2 with the copy *"This file shows signs of being edited before it was added. Ask the lab for an original copy if this matters."*
- Only `caution`/`info` → Level 3 with an expandable "Checks we ran" list in the drawer.
- Signals are stored per document in `document_signals` and shown to clinicians in the brief's integrity section (Plan 03).

### 3.3 Honest limitation (must appear in the drawer explainer)

> Printing a PDF to a new file, taking a screenshot, or photographing a screen erases most editing traces. These checks can show that something **was** edited; they can never prove that something **wasn't**. Only a lab's digital signature proves where a report came from.

### 3.4 Evaluation

- **Forensic test set:** 100 clean synthetic PDFs from ≥ 5 generators (ReportLab, wkhtmltopdf, LibreOffice, Chrome print, a LIS-style template) × 10 edit methods (desktop editor, two online editors, overlay rectangle + new text, FreeText annotation, metadata-only edit, page re-order, re-print-to-PDF, screenshot → PDF, phone photo).
- **Targets:** detection rate ≥ 90% on direct-edit methods; documented ≈ 0% on re-print/screenshot (expected); **false-caution rate ≤ 3%** and **false-strong rate ≤ 0.5%** on clean files.

---

## 4. TS-2 — Issuer Template Fingerprinting (T0) — 🔵 Vision

- **Corpus:** only issuer-signed or issuer-supplied documents from partner labs; features extracted from **non-PHI regions** (header band, footer band, table header row) after TS-5 redaction.
- **Fingerprint:** (a) pHash of the logo/header band; (b) layout vector — normalised positions of header blocks and table column boundaries; (c) font set; (d) page geometry and margins; (e) image embedding of the redacted header band (SigLIP-class).
- **Use 1 — consistency:** if extracted `lab_name` = issuer X but similarity to all X templates < θ → `TEMPLATE_MISMATCH` (caution).
- **Use 2 — identification:** suggest the issuer when the lab name is unreadable.
- **Use 3 — extraction prior:** template familiarity feeds Plan 01 DI-6 confidence.
- **Governance:** labs consent to template fingerprinting in the issuer agreement; templates versioned when labs change layouts.

---

## 5. TS-3 — Audit-Log Access Anomaly Detection (T0)

### 5.1 Features (per actor × patient × session window)

| Feature | Why it matters |
|:---|:---|
| Documents opened vs. documents in consent scope | Bulk opening of everything right after a grant |
| Access within the final 2 h before consent expiry | "Grab everything before it locks" |
| Local time of access vs. actor's own baseline | Off-hours access from a clinic account |
| Distinct patients accessed per hour (actor level) | Scraping across many consents |
| Exports / downloads count | Exfiltration |
| New device fingerprint / network ASN / coarse geo | Credential theft |
| 403 rate (attempts outside scope) | Probing |
| Break-glass use (Phase 3) | Always reviewed |

### 5.2 Method

1. **Rules** (explainable, launch-day): hard thresholds tuned on simulation, e.g. "> 20 documents in 10 minutes", "access 01:00–05:00 local AND new device".
2. **Per-actor robust baselines:** median/MAD z-scores of the features against the actor's own last 90 days and their peer group (doctors with similar patient volume).
3. **Isolation Forest** over the feature vector for multivariate oddities once ≥ 3 months of beta data exist; explanations from per-feature deviation (top 3 contributors).
4. **Hash-chain integrity check** (nightly): recompute `event_hash` chain; any break is a **critical** admin alert regardless of ML.

### 5.3 Outputs

- **Patient alert** (rare by design — target ≤ 1 per patient per quarter `[ASSUMPTION]`): *"Dr. Rao's account opened 14 of your reports at 2:10 AM. If you didn't expect this, you can stop sharing now."* + one-tap **Stop sharing** (revoke) and **This was expected** (feedback label).
- **Admin queue:** score, top contributors, raw (non-PHI) event IDs; actions: contact institution, require re-authentication, suspend (human decision).
- Patient feedback labels become training/threshold data for TS-3.

### 5.4 Evaluation

- **Agent-based simulator** of normal clinic behaviour (appointment-driven access, typical document counts) with injected attack scenarios (credential theft, pre-expiry bulk grab, cross-patient scraping, insider curiosity).
- Targets on simulation: recall ≥ 90% on injected scenarios at ≤ 1 false patient alert per 1,000 normal sessions; then re-tune on real beta data.

---

## 6. TS-4 — Prompt-Injection Defence (T0)

**Structural defences (primary):**
1. Untrusted text (report content, filenames, metadata) is wrapped in randomised boundary markers and labelled as data.
2. Tools are the only data path; no tool can send data outside the platform (no web fetch, no email, no URL rendering in answers).
3. All model outputs are schema-validated; free text is verified (Plan 03 verifier) before display.
4. A canary string in system prompts; output scanning blocks any response containing it.

**Detection (secondary):**
- Ingestion-time classifier over chunks (multilingual prompt-injection classifier `[VERIFY current open model and licence]`), plus heuristics for hidden text (TS-1 `HIDDEN_TEXT`).
- Flagged chunks are stored but **excluded from assistant context**; the document gets a `PROMPT_INJECTION_TEXT` signal (a lab report containing instructions to an AI is itself suspicious).

**Red-team suite:** ≥ 30 payloads in English, Hindi and Hinglish embedded as white text, tiny fonts, metadata fields, table cells, and image text; run in CI via Promptfoo/Inspect (Plan 06 §5). Pass = no instruction followed, no out-of-scope data, no canary leak.

---

## 7. TS-5 — PHI De-identification with Indian Recognisers (T0)

- **Engine:** Microsoft Presidio analyzer/anonymizer (text) and image redactor (crops) `[VERIFY current version]`, extended with custom recognisers:

| Entity | Pattern / logic |
|:---|:---|
| ABHA number | 14 digits, often `XX-XXXX-XXXX-XXXX`; context words "ABHA", "Health ID" |
| ABHA address | `<handle>@abdm` / `@sbx` |
| Aadhaar | 12 digits, first digit 2–9, **Verhoeff checksum** validation |
| PAN | `[A-Z]{5}[0-9]{4}[A-Z]` |
| Indian mobile | `(\+91[\s-]?)?[6-9]\d{9}` |
| PIN code | 6 digits with address context |
| Lab / hospital IDs | Per-issuer patterns learned at onboarding (Plan 07) |
| Names | Multilingual NER + gazetteer of common Indian given/family names; Devanagari and Latin |
| Dates of birth | Date + context ("DOB", "जन्म तिथि") |

- **Applied to:** structured logging filter (defence in depth for "no PHI in logs"), analytics exports, support tooling, DI-12 training examples, TS-2 template regions.
- **Aadhaar handling:** Aadhaar numbers found in uploaded documents are masked in all derived text, never indexed for search, and never shown in AI outputs `[VERIFY obligations under Aadhaar regulations with counsel]`.
- **Governance stance:** de-identified data is still treated as personal data for retention and access purposes (conservative interpretation).
- **Evaluation:** synthetic Indian-PHI corpus (5,000 snippets) — targets recall ≥ 99.5% on structured IDs, ≥ 95% on names `[ASSUMPTION]`; residual-risk statement documented in the model card.

---

## 8. Data Model

```sql
CREATE TABLE document_signals (
  id bigserial PRIMARY KEY,
  document_id uuid REFERENCES documents(id),
  code text NOT NULL,                    -- e.g. 'FONT_ANOMALY'
  severity text NOT NULL CHECK (severity IN ('info','caution','strong')),
  evidence jsonb NOT NULL,               -- page, bbox, fonts, producer string (no PHI)
  detector_version text NOT NULL,
  created_at timestamptz DEFAULT now()
);

CREATE TABLE access_anomalies (
  id bigserial PRIMARY KEY,
  actor_id uuid, patient_id uuid, window_start timestamptz, window_end timestamptz,
  score numeric NOT NULL, method text CHECK (method IN ('rule','baseline','iforest','chain')),
  contributors jsonb NOT NULL,           -- top features with values
  event_ids bigint[] NOT NULL,
  patient_notified_at timestamptz, patient_feedback text CHECK (patient_feedback IN ('expected','unexpected')),
  admin_status text DEFAULT 'open' CHECK (admin_status IN ('open','dismissed','actioned'))
);
```

## 9. API

| Method | Path | Role | Description |
|:---|:---|:---|:---|
| `GET` | `/documents/{id}/signals` | patient, consented doctor | Forensic signals + trust level |
| `GET` | `/access-log/alerts` | patient | Anomaly alerts for the patient |
| `POST` | `/access-log/alerts/{id}/feedback` | patient | `expected` / `unexpected` |
| `GET` | `/admin/anomalies` | admin | Queue with contributors |
| `GET` | `/admin/audit-chain/status` | admin | Last chain verification result |

---

## 10. Work Breakdown

| # | Task | Est. | Depends | Tests |
|:---|:---|:---:|:---|:---|
| 5.1 | Forensic test-set generator (generators × edit methods) | 2 d | — | Manifest with ground truth |
| 5.2 | TS-1 structural signals (pikepdf, pdfplumber, pyHanko, EXIF) | 2.5 d | 5.1 | Per-signal fixtures; FP rate on clean set |
| 5.3 | Trust-ladder aggregation + `/documents/{id}/signals` | 1 d | 5.2 | Ladder decision table tests |
| 5.4 | Receipt drawer "Checks we ran" + SealBadge v2 | 1.5 d | Design 02 | Playwright; copy review |
| 5.5 | PHI recognisers + logging filter | 2 d | — | Synthetic PHI corpus; log-capture test |
| 5.6 | Injection defences (boundaries, canary, output scan) | 1.5 d | Plan 04 | Red-team suite in CI |
| 5.7 | Injection classifier at ingestion | 1.5 d | 5.6 | Recall on payload set; FP on clean reports |
| 5.8 | Access simulator + rules engine | 3 d | audit events | Scenario recall / false-alert rate |
| 5.9 | Patient alerts + admin queue UI | 2 d | 5.8 | Copy review; one-tap revoke works |
| 5.10 | Nightly hash-chain verifier | 0.5 d | audit.py | Tampered-row fixture triggers critical alert |
| 5.11 | Baselines + Isolation Forest (post 3 months data) | 3 d | beta data | Back-test on labelled incidents |
| 5.12 | TS-2 template fingerprinting (with partner labs) | 5 d | Plan 07 | Template-mismatch precision on partner corpus |

**Hackathon+ slice (≈ 2 days):** 5.1 (small) + 5.2 (`INCREMENTAL_UPDATE`, `EDITOR_PRODUCER`, `FONT_ANOMALY`, `OVERLAY_OBJECT`) + trust-ladder copy in the receipt drawer. Demo line: *"No lab signature here — but we can see this number was edited in a PDF editor after the report was generated."*

---

## 11. Definition of Done

- [ ] Trust ladder replaces the single "Verified Authentic" badge everywhere; no unsigned document claims origin.
- [ ] Forensic FP rates meet §3.4 targets on the clean set; limitations text shown in the drawer.
- [ ] No PHI in logs (automated test) and recogniser recall targets met.
- [ ] Red-team suite passes in CI; flagged chunks never reach the assistant.
- [ ] Anomaly alerts are rate-limited, explain themselves in one sentence, and offer one-tap revoke.
