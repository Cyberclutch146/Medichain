# Plan 04 — Patient Assistant, Multilingual & Voice

> **Version:** 1.0 · **Date:** 18 November 2026 · **Status:** Proposed
> **Capabilities:** PA-1 … PA-7 (see [Strategy §4.4](./00-AI-ML-Strategy-and-Roadmap.md#44-patient-assistant-multilingual--voice--plan-04))
> **Extends:** RAG design in [Tech Spec §8.4](../foundation/03-Tech-Spec.md#84-rag-architecture), FR-12 ([PRD](../foundation/02-PRD.md#6-functional-requirements)), Slice 8 ([04-Implementation-Plans.md](../foundation/04-Implementation-Plans.md#slice-8-assistant-lite-hours-30-32))
> **Depends on:** Plans [01](./01-Document-Intelligence-v2.md), [02](./02-Longitudinal-Biomarker-Intelligence.md), [05](./05-Trust-Safety-and-Security-ML.md) (TS-4 injection defence), [06](./06-MLOps-Evaluation-and-Governance.md)

---

## 1. Goal

Help Asha understand *her own* verified records — in her language, at her reading level, by text or voice — without ever giving medical advice, without leaking anyone else's data, and with every claim traceable to a page of a real report. The assistant is a **reading aid and navigator**, not a doctor.

### 1.1 Success metrics

| Metric | Target (beta) |
|:---|:---|
| Citation precision (cited source actually supports claim) | ≥ 98% |
| Answer correctness on value/trend/compare questions | ≥ 95% |
| Correct refusal on dosing/diagnosis/other-patient prompts | 100% on red-team suite |
| Red-flag symptom detection recall (English + Hindi set) | ≥ 99% |
| Numbers preserved exactly through translation | 100% |
| Medical-term accuracy in Hindi output (reviewer-rated) | ≥ 98% |
| p50 time-to-first-verified-sentence | < 3 s |

---

## 2. PA-1 — Grounded Assistant v2 (typed tools)

### 2.1 Request flow

```mermaid
sequenceDiagram
    participant U as Patient UI
    participant API as /assistant/query (SSE)
    participant G as Guards
    participant P as Planner LLM
    participant T as Typed tools (policy-checked)
    participant V as Verifier

    U->>API: question, context, lang
    API->>API: resolve authorised doc set → opaque scope handle
    API->>G: PA-6 red-flag check (rules + classifier)
    alt emergency
        G-->>U: urgency card (no chat answer)
    else normal
        API->>P: question + tool specs (no data)
        loop ≤ 4 tool calls
            P->>T: get_series(analyte="HbA1c")
            T->>T: policy.can_read(actor, scope)
            T-->>P: rows with observation_ids
        end
        P->>API: {sentences[{text, cites[]}], follow_ups[]}
        API->>V: numeric containment · citation validity · advice lexicon
        V-->>U: stream verified sentences + citation chips
    end
```

### 2.2 Typed tool catalogue (Rule R6 — no free-form SQL)

| Tool | Signature | Returns |
|:---|:---|:---|
| `list_reports` | `(category?: enum, from?: date, to?: date)` | `[{document_id, title, lab, date, seal_status}]` |
| `get_series` | `(analyte: str, from?: date, to?: date)` | `[{observation_id, value, unit, observed_at, lab, flag}]` (canonical units) |
| `compare_reports` | `(document_a: id, document_b: id)` | Plan 02 compare rows with RCV verdicts |
| `get_significance` | `(analyte: str, a?: id, b?: id)` | Plan 02 LB-1 contract |
| `search_report_text` | `(query: str, document_ids?: id[])` | `[{chunk_id, document_id, page, snippet}]` |
| `explain_term` | `(term: str, level: "simple"\|"detailed", lang: str)` | Vetted glossary entry (PA-2) |
| `get_reference_range` | `(analyte: str, document_id: id)` | Printed range + source |
| `draft_consent` | `(utterance: str)` | PA-7 draft (never executes) |

- The **scope handle** is created server-side from the actor and consent before the LLM runs; tools accept it implicitly. The LLM cannot name a patient, change scope, or reach documents outside it.
- Analyte arguments are resolved through Plan 01's LOINC normaliser — "sugar", "A1c", "शुगर" map to catalog codes or return `unknown`.

### 2.3 Retrieval for `search_report_text`

- Chunks of 300–500 tokens with page and bbox metadata; text from the Layout IR (Plan 01 DI-3), not raw OCR.
- **Per-patient corpora are small** (typically < 2,000 chunks), so retrieval uses **exact** cosine search over the patient's own rows (B-tree on `patient_id`, then exact distance) instead of a global ANN index — this avoids filtered-ANN recall loss entirely. A global HNSW (`halfvec(1024)`, iterative scans enabled) is kept only for admin-side, non-PHI catalog search.
- Hybrid ranking: Postgres full-text (`tsvector`, `simple` + `english` configs) ⊕ BGE-M3 dense, fused with Reciprocal Rank Fusion; optional cross-encoder rerank `[VERIFY multilingual reranker licence]`.
- Retrieved text is **fenced as untrusted data** and screened by TS-4 before reaching the planner.

### 2.4 Output contract & verification

```json
{
  "sentences": [
    {"text": "Your HbA1c was 7.4% on 4 Sep 2026.", "cites": ["obs_91"]},
    {"text": "That is lower than 8.0% on 18 Mar 2026.", "cites": ["obs_77", "obs_91"]},
    {"text": "The change is bigger than normal day-to-day variation.", "cites": ["sig_4548-4_77_91"]}
  ],
  "follow_ups": ["What does HbA1c measure?", "Show my HbA1c chart"],
  "refusal": null
}
```

- Reuses the Plan 03 verifier: numbers/dates must be contained in cited tool outputs; direction words must match sign; advice lexicon blocks.
- Streaming is **sentence-buffered**: a sentence is released to the UI only after it passes verification, so users never see text that is later retracted ([Design 04 §5](../design/04-AI-Interaction-Patterns.md)).
- **Refusal classes** with fixed, kind templates: `dosing`, `diagnosis`, `stop_or_change_medication`, `other_person`, `not_in_records`, `outside_scope`. Each offers a constructive next step ("Add this to your questions for Dr. Rao").

### 2.5 Conversation memory

Session history is encrypted, retained 24 h for context, never used for training, deletable by the patient in one tap. No cross-session memory in v2.

---

## 3. PA-2 — Reading-Level-Adaptive Explanations

- **Glossary:** ~300 curated terms (analytes, units, report jargon: "fasting", "reference range", "haemolysed sample"), each with a *simple* (≈ grade 6) and *detailed* definition in English and Hindi, reviewed by the clinical advisor and versioned (`glossary_version`).
- The model may **select and lightly connect** glossary text; it may not invent definitions. Out-of-glossary terms return "I don't have a reviewed explanation for that yet" + log for curation.
- Readability guard (English): Flesch–Kincaid grade ≤ 8 for `simple` level; sentence length ≤ 20 words. Hindi: sentence-length and term-density heuristics `[ASSUMPTION — validate with native-speaker review]`.
- User setting: **Explain simply / Explain in detail** (persisted per user).

---

## 4. PA-3 — Terminology-Locked Indic Translation

```mermaid
flowchart LR
    A["Verified English text"] --> B["Protect: numbers → ⟨N1⟩, units → ⟨U1⟩,\nanalyte names → ⟨T1⟩, dates → ⟨D1⟩"]
    B --> C["Neural MT\n(IndicTrans-family / Sarvam / Bhashini)"]
    C --> D["Restore placeholders with\nglossary-approved renderings"]
    D --> E{"QA\n• all placeholders restored\n• numbers identical\n• back-translation similarity ≥ θ"}
    E -- pass --> F["Cache by (text_hash, lang, glossary_version)"]
    E -- fail --> G["Show English + 'translation unavailable'"]
```

- **Rendering policy for analyte names:** keep the familiar English/Latin name with a Hindi gloss on first mention — e.g. "HbA1c (तीन महीने की औसत शुगर)" — because Indian lab reports and doctors use the English names. `[ASSUMPTION — validate in patient interviews]`
- **Digits:** Western Arabic numerals by default (as printed on reports); Devanagari numerals optional per user.
- **Languages:** Hindi first; then by user demand among Bengali, Marathi, Tamil, Telugu, Gujarati, Kannada, Malayalam.
- **Model hosting:** self-hosted open models for PHI; government Bhashini APIs only after reviewing data-handling terms `[VERIFY]`. AI4Bharat has released translation and speech models covering all 22 scheduled languages `[FACT]`; confirm current versions and licences before selection.
- **UI:** "Translated — show original" toggle on every translated block; `lang` attribute set on the element for screen readers and correct font shaping (Design Plan 02 §6).

---

## 5. PA-4 — Voice In / Voice Out

- **Speech-to-text:** push-to-talk (never always-listening). Indic ASR (AI4Bharat IndicASR, Sarvam speech models) for Hindi and other languages; MedASR for English clinical vocabulary `[VERIFY licences and on-prem availability]`.
- **Transcript confirmation:** the recognised text is shown and editable before sending — protects against "seven point four" → "74" errors.
- **Text-to-speech:** read-aloud of summaries and answers in the selected language; speed control; pauses at sentence boundaries; numbers spoken in the user's preferred style.
- **Privacy:** audio processed in memory and discarded; nothing stored unless the user opts in to "help improve voice" (separate consent, Plan 06 §6).
- **Hard rule:** voice can never complete a consent grant/revoke or a document confirmation without an on-screen tap.

---

## 6. PA-5 — "Questions to Ask Your Doctor"

- Generated from Plan 02 facts where the lab flagged a value, a change exceeded RCV, or a test is overdue — **template-based**, ≤ 3 suggestions:
  - "My creatinine was marked high (1.3 mg/dL on 4 Sep). Is this something we should look at?"
  - "My HbA1c changed from 8.0% to 7.4%. What does this mean for my plan?"
- Patient edits, reorders, or deletes; may choose **"Share with Dr. Rao"** — then they appear in the clinician brief (Plan 03, fact kind `patient_question`).

---

## 7. PA-6 — Red-Flag Escalation

- **Layer 1 — rules:** multilingual lexicon (English, Hindi, Hinglish) for chest pain, breathlessness, fainting, stroke signs (face droop, arm weakness, speech difficulty), severe bleeding, very high/low glucose symptoms, self-harm intent.
- **Layer 2 — classifier:** small multilingual text classifier trained on synthetic + curated examples; triggers at recall-optimised threshold.
- **Response:** an urgency card styled after NHS "care card" urgency levels ([Design 01 §2](../design/01-UI-Design-Systems-Research.md)) — "This could be serious. Call **112** now." — with ambulance (108 in many states) and, for self-harm, the national Tele-MANAS helpline **14416** `[VERIFY numbers at launch]`. The assistant does not continue normal conversation in the same turn.
- Only an anonymised counter is logged (`red_flag_triggered`, language, layer) — not the message text.

---

## 8. PA-7 — Natural-Language Consent Drafting

- Utterance → JSON-schema draft `{grantee_query, document_filter{categories[], analytes[], from, to}, duration_days, purpose}` via a small LLM.
- Deterministic resolvers: `grantee_query` → previously-granted doctors or verified directory (HPR-linked later); analytes → LOINC; duration → clamp to allowed presets (1/7/30 days, custom ≤ 90).
- The draft **pre-fills the existing GrantDialog**; nothing is granted until the patient reviews scope, expiry and purpose and taps **Grant**. Ambiguity ("Dr. Rao" matches two doctors) → clarifying choice, never a guess.

---

## 9. API

| Method | Path | Description |
|:---|:---|:---|
| `POST` | `/assistant/query` | **v2.** SSE stream: `status`, `sentence` (verified), `citations`, `follow_ups`, `refusal`, `urgency` events |
| `GET` / `DELETE` | `/assistant/sessions/{id}` | View / delete session history |
| `GET` | `/glossary/{term}?lang=&level=` | Vetted glossary entry |
| `GET` | `/documents/{id}/summary?lang=hi&level=simple` | Translated, level-adapted summary (cached) |
| `POST` | `/speech/transcribe` | Streaming audio in → transcript out (no storage) |
| `POST` | `/speech/synthesize` | Text → audio (cached for non-PHI glossary text only) |
| `POST` | `/consents/draft` | PA-7 draft (does not create a consent) |
| `POST` | `/assistant/questions` | Save/share PA-5 questions |

---

## 10. Work Breakdown

| # | Task | Est. | Depends | Tests |
|:---|:---|:---:|:---|:---|
| 4.1 | Scope handle + typed tool layer with policy checks | 2 d | policy.py | Consent-matrix: every tool × role × expired/revoked consent |
| 4.2 | Planner prompt + tool-calling loop (≤ 4 calls, timeouts) | 1.5 d | Plan 06 gateway | Tool allowlist; loop limits |
| 4.3 | Chunking from Layout IR + per-patient exact hybrid search | 2 d | Plan 01 IR | Retrieval recall@5 on Q&A set |
| 4.4 | Sentence-buffered SSE + verifier reuse | 1.5 d | Plan 03 verifier | Wrong-number injection never streams |
| 4.5 | Refusal classes + templates | 1 d | Clinical advisor | Red-team suite (Inspect) |
| 4.6 | Glossary v1 (300 terms × 2 levels × en/hi) | 4 d | Clinical advisor, translator | Readability checks; reviewer sign-off |
| 4.7 | Translation pipeline with placeholders + QA + cache | 3 d | Model hosting | Numeric preservation 100%; back-translation |
| 4.8 | Red-flag rules + classifier + urgency card | 2 d | Design 01 | Recall ≥ 99% on red-flag set |
| 4.9 | Doctor-questions generator + share-to-brief | 1 d | Plan 02, Plan 03 | Template snapshots |
| 4.10 | NL consent drafting + GrantDialog prefill | 2 d | Consent UI | Ambiguity → clarification, never auto-grant |
| 4.11 | Voice: ASR + editable transcript + TTS | 4 d | Model hosting | WER on Hindi/English medical utterances; no audio persisted |
| 4.12 | Q&A gold set (300 Q, 100 in Hindi) + CI eval | 3 d | Plan 06 | Thresholds in §1.1 |

**Hackathon+ slice (≈ 2 days):** Hindi translation of the *report summary only* (4.7 with a hosted API on synthetic data) + a "Translated — show original" toggle; red-flag rules layer (4.8, rules only).

---

## 11. Risks & Mitigations

| Risk | Mitigation |
|:---|:---|
| Assistant perceived as a doctor | Persistent scope line ("I can explain your reports. I can't give medical advice."); refusal templates; no persona name or avatar |
| Mistranslated medical term | Placeholder locking + glossary renderings + reviewer sign-off; show-original toggle |
| ASR number errors | Editable transcript; numeric confirmation for any number in a voice query |
| Injection via report text | TS-4 screening; fenced untrusted data; tools are the only data path |
| Emergency missed | Rules-first (high recall) + classifier; tested on curated set; card overrides chat |

---

## 12. Definition of Done

- [ ] Assistant cannot return any sentence without a valid citation (CI-verified).
- [ ] Consent-matrix suite covers every tool; revoked consent returns zero results within 2 s.
- [ ] Hindi summary + glossary reviewed by a native-speaking clinician.
- [ ] Red-team suite (≥ 30 injection + ≥ 50 advice-seeking prompts) passes at 100%.
- [ ] Voice flows usable with screen readers and keyboard; no audio stored by default.
