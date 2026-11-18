# Handoff — AI/ML Expansion & Design Documentation (v1.1)

> **Date:** 18 November 2026
> **Branch:** `claude/ecstatic-lamport-fje8le`
> **Commit:** `44519da` — *docs: add AI/ML expansion plans, design system research, and v1.1 doc updates*
> **Scope of this work:** documentation only. **No application code was changed.**

---

## 1. Status at a Glance

| Item | State |
|:---|:---|
| Research (AI/ML landscape, design systems, motion libraries) | ✅ Done |
| New docs: `docs/ai-ml/` (8 files), `docs/design/` (4 files), `docs/README.md`, `AGENTS.md` | ✅ Written and committed locally |
| Existing docs updated to v1.1 (README, PRD, Tech Spec, Implementation Plans, DESIGN.md, PRODUCT.md, Design-context, pros-and-cons, Deep Analysis) | ✅ Committed locally |
| Link/anchor check (26 files) and Mermaid render check (31 diagrams) | ✅ 0 problems |
| **Push to GitHub** | ❌ **Blocked — 403, no GitHub access for this repo** |
| Frontend code changes for the defects found | ⏳ Not started (out of scope for this pass) |

---

## 2. ⚠️ First Action: Unblock the Push

The commit exists only in the session container and in a patch file. The push failed five times with:

```
remote: Claude doesn't have GitHub access to Cyberclutch146/Medichain for your organization.
fatal: unable to access 'https://github.com/Cyberclutch146/Medichain/': The requested URL returned error: 403
```

**Fix (repository owner):**
1. Reconnect GitHub at <https://claude.ai/connect-github>.
2. If the Claude GitHub App is not installed on `Cyberclutch146/Medichain`, install it from <https://github.com/apps/claude/installations/select_target> (an org owner may need to do this).
3. Then push the branch (or ask Claude to):

```bash
git push -u origin claude/ecstatic-lamport-fje8le
```

**If the session container is gone**, apply the patch that was sent in chat (`medichain-docs-v1.1.patch`) on top of `0b7d841`:

```bash
git checkout -B claude/ecstatic-lamport-fje8le 0b7d841
```

```bash
git am medichain-docs-v1.1.patch
```

---

## 3. What Was Delivered

### 3.1 New documents

| Path | What it is |
|:---|:---|
| [`docs/README.md`](./docs/README.md) | Documentation map: reading order by role, catalogue, conventions, docs changelog |
| [`AGENTS.md`](./AGENTS.md) | Rules for AI coding agents (security, AI rules R1–R10, UI gates, definition of done) — the README referenced it but it didn't exist |
| [`docs/ai-ml/00-AI-ML-Strategy-and-Roadmap.md`](./docs/ai-ml/00-AI-ML-Strategy-and-Roadmap.md) | 10 binding AI rules, regulatory risk tiers T0–T3, 34-capability catalogue, scored prioritisation, target architecture, Nov 2026 model strategy, phased roadmap, stage gates G1–G4 |
| [`docs/ai-ml/01-Document-Intelligence-v2.md`](./docs/ai-ml/01-Document-Intelligence-v2.md) | Capture-quality gate, doc classifier, layout IR, **pointer-based extraction**, crop re-read, **conformal auto-accept (≤ 1% error)**, LOINC + Indian lexicon, UCUM, Rx parsing (`1-0-1`) |
| [`docs/ai-ml/02-Longitudinal-Biomarker-Intelligence.md`](./docs/ai-ml/02-Longitudinal-Biomarker-Intelligence.md) | **Reference Change Value** ("is this change real?"), personal baselines, trends/change-points, eGFR/eAG, doctor-set reminders |
| [`docs/ai-ml/03-Clinician-Copilot-and-Pre-Consult-Brief.md`](./docs/ai-ml/03-Clinician-Copilot-and-Pre-Consult-Brief.md) | Facts table → cited narrative → **numeric/direction verifier** → fallback; since-last-visit; medication timeline; FHIR IPS |
| [`docs/ai-ml/04-Patient-Assistant-Multilingual-Voice.md`](./docs/ai-ml/04-Patient-Assistant-Multilingual-Voice.md) | Typed-tool RAG (no LLM SQL), sentence-verified streaming, glossary, terminology-locked Hindi, voice, red-flag escalation, NL consent drafting |
| [`docs/ai-ml/05-Trust-Safety-and-Security-ML.md`](./docs/ai-ml/05-Trust-Safety-and-Security-ML.md) | **Trust ladder** (5 seal levels), PDF/image forensics, issuer template fingerprints, audit-log anomaly detection, injection defence, Indian PHI de-identification |
| [`docs/ai-ml/06-MLOps-Evaluation-and-Governance.md`](./docs/ai-ml/06-MLOps-Evaluation-and-Governance.md) | Model gateway with `data_class` PHI routing, `model_runs` provenance, gold sets, CI gates, red-teaming, AI consents, drift monitoring, bottom-up cost model, CDSCO/SAHI/BODH governance |
| [`docs/ai-ml/07-Issuer-and-Lab-Intelligence.md`](./docs/ai-ml/07-Issuer-and-Lab-Intelligence.md) | Lab pre-issuance QA, ML delta checks, assisted LIS→LOINC mapping, ABDM FHIR bundles — the "why would a lab sign?" answer |
| [`docs/design/01-UI-Design-Systems-Research.md`](./docs/design/01-UI-Design-Systems-Research.md) | Survey (NHS, GOV.UK, UX4G, Carbon, Primer, Atlassian, Material 3 Expressive, Liquid Glass, shadcn/Base UI, React Aria), DTCG tokens, motion libraries, animated-collection audit, **measured contrast audit**, decisions D1–D10 |
| [`docs/design/02-Design-System-v2-Implementation-Plan.md`](./docs/design/02-Design-System-v2-Implementation-Plan.md) | 11 audit findings, 3-tier DTCG tokens, Style Dictionary v5 → Tailwind v4, fonts, component inventory, SealBadge v2 spec, i18n, budgets, CI gates |
| [`docs/design/03-Motion-and-Animated-Components-Plan.md`](./docs/design/03-Motion-and-Animated-Components-Plan.md) | Motion thesis, tokens, **"The Seal"** focal storyboard (event-driven), per-component specs, library choices, perf & reduced-motion testing |
| [`docs/design/04-AI-Interaction-Patterns.md`](./docs/design/04-AI-Interaction-Patterns.md) | Provenance line, citation chips, verbal confidence, significance line, streaming, refusals, NHS-style urgency card, trust ladder UI, anomaly alerts, consent drafts, copy & a11y checklists |

### 3.2 Updated documents (v1.1)

| File | Main changes |
|:---|:---|
| `README.md` | Project status table; §4.1 stack table; §5.2 RAG uses typed tools; contract known-gaps warning; **§5.4 AI expansion**; §7 tokens aligned to DESIGN.md + **§7.4 design plans**; ERD (`observed_at`, `observation_revisions`, `model_runs`); salt moved out of header; planned AI endpoints; **ADR-04…08**; current vs planned repo tree; §13.0 run-the-prototype; §14.0 quality gates; **Roadmap C**; cost note; §19 docs map |
| `02-PRD.md` | F9–F15, **FR-19…FR-31**, AI/motion/token NFRs, 4 new user stories, new metrics, AI regulatory/cost risks, expanded out-of-scope |
| `03-Tech-Spec.md` | Stack + model strategy (Gemma 4, MedGemma 1.5, PaddleOCR-VL, BGE-M3), tokens table, `ai/` module, ERD + design notes (audit-chain concurrency), typed-tool RAG + verifier, §8.6 pointer, testing matrix |
| `04-Implementation-Plans.md` | AGENTS.md marked done; checklist items 9–10; gold set ≥ 200; **§11 AI/ML track (Hackathon+ slices 9–12)**; **§12 Design System v2 & Motion track** |
| `DESIGN.md` | Contrast-corrected tokens, `rule-strong`, `ai-provenance`, `caption` style, font-loading rule, trust-ladder badge, **Motion** and **AI-Generated Content** sections, new don'ts, changelog |
| `PRODUCT.md`, `Design-context.md`, `01-Deep-Analysis.md`, `pros-and-cons.md` | Planned AI capabilities/constraints; 2026 research addendum; fact re-check note; **§11 status table** mapping each critique item to its plan |
| All root docs | Broken `file:///D:/…` blueprint links → relative links |
| `README.md`, `03-Tech-Spec.md` | Fixed 3 **pre-existing** Mermaid syntax errors that broke diagrams on GitHub |

---

## 4. Key Decisions Recorded

| Decision | Where |
|:---|:---|
| AI must strengthen the wedge (authenticity, access transparency, clinician synthesis), not re-build commoditised PHR features | AI Strategy §1 |
| Numbers from code, words from models; citations verified before display | ADR-04, AI rules R1–R2 |
| Typed tools only — no LLM-generated SQL | ADR-05, AI Plan 04 §2.2 |
| PHI routing enforced in code (`data_class`); production refuses to boot with a free-tier provider | ADR-03 enforcement, AI Plan 06 §2 |
| Five-level trust ladder replaces "Verified Authentic" | ADR-06, AI Plan 05 §2 |
| Forecasting / risk prediction / drug-interaction advice not built (tier T3) | AI Strategy §3, §10 |
| DTCG 2025.10 tokens → Style Dictionary v5 → Tailwind v4 | ADR-07, Design Plan 02 |
| CSS-first motion + Motion (LazyMotion), NumberFlow, Sonner; one focal moment ("The Seal"); no fake progress timers | ADR-08, Design Plan 03 |
| shadcn/ui on **Base UI** (Radix fallback) — confirm at `shadcn init` | Design Research §5 |

---

## 5. Defects Found in the Existing Frontend (not yet fixed in code)

Documented in [Design Plan 02 §2](./docs/design/02-Design-System-v2-Implementation-Plan.md#2-current-state-audit-18-nov-2026). The DESIGN.md values are updated; `frontend/` still has the old behaviour.

| # | Defect | Fix | Effort |
|:---:|:---|:---|:---:|
| 1 | `--color-muted` `#6B7280` = 4.40:1 on paper (fails AA) | → `#5F6673` in `globals.css` | 5 min |
| 2 | `--color-vermilion` `#DC2626` = 4.39:1 on paper (fails AA) | → `#B91C1C` | 5 min |
| 3 | Verdigris text on sage = 4.11:1 | Use `verdigris-hover` `#186358` for text on sage | 15 min |
| 4 | Search input border `#E5E7EB` = 1.24:1 (fails WCAG 1.4.11) | Add `--color-rule-strong: #878E9B` for form controls | 10 min |
| 5 | Inter declared but never loaded | `next/font` in `app/layout.tsx` | 15 min |
| 6 | `shadow-xs` is a no-op in Tailwind 3.4 (7 usages) | Use `shadow-sm`, or migrate to Tailwind v4 | 5 min |
| 7 | `animate-fade-in` undefined (toast) | Define keyframes or switch to Sonner | 15 min |
| 8 | `text-[11px]` used for hashes/metadata | Minimum 13px (`caption`) | 20 min |
| 9 | Single "Verified Authentic" badge over-claims origin | SealBadge v2 trust ladder | 0.5–1 d |
| 10 | Simulated progress via `setTimeout` (dropzone, verifier demo) | Label as simulation now; SSE-driven later | 15 min now |

Items 1–8 are a ~1.5-hour hackathon-safe batch ([Implementation Plans §12](./04-Implementation-Plans.md#12-design-system-v2--motion-track)).

---

## 6. Recommended Next Steps (in order)

1. **Push the branch** (§2) and open a PR if desired.
2. **Apply the frontend defect batch** (§5 items 1–8), then run an axe/contrast check.
3. **Hackathon+ slices 9–12** ([Implementation Plans §11.1](./04-Implementation-Plans.md#111-hackathon-slices-after-slice-8-synthetic-data--10-extra-hours)): PDF forensic signals + trust ladder (3 h), RCV significance (2 h), cited brief v0 (3 h), Hindi summary (2 h).
4. **Resolve the `[VERIFY]` items** most likely to change plans (§7, top block) before any procurement or real data.
5. **Customer evidence** — still the biggest gap ([pros-and-cons §11](./pros-and-cons.md#11-status-update--18-november-2026)): patient/GP interviews, a design-partner lab, LOIs. AI Plan 07's lab value proposition is a hypothesis until a lab confirms it.
6. Beta foundation per [AI Plan 06](./docs/ai-ml/06-MLOps-Evaluation-and-Governance.md#12-work-breakdown) (gateway, gold set ≥ 200, benchmarks, cost model) and [Design Plan 02](./docs/design/02-Design-System-v2-Implementation-Plan.md#9-work-breakdown) (tokens, Tailwind v4, primitives).

---

## 7. Open `[VERIFY]` Items

Research was done on 18 Nov 2026, partly from secondary sources. These must be checked against primary sources before relying on them.

**Could change plans or carry legal/safety weight:**
- CDSCO Medical Device Software guidance — read primary circular `CDSCO/MD/GD/MDSW/01/2026`; obtain a written classification opinion for T2 features (AI Strategy §3, AI Plan 06 §10.3).
- Aadhaar-number handling obligations in uploaded documents — counsel (AI Plan 05 §7).
- Emergency/helpline numbers (112, 108, Tele-MANAS 14416) at launch (AI Plan 04 §7).
- Within-subject biological-variation values and the EFLM database's reuse terms (AI Plan 02 LB-1).
- eGFR (CKD-EPI 2021) validity in Indian populations; creatinine method comparability rules — clinical advisor (AI Plan 02).
- Every seeded LOINC code against the LOINC release used (AI Plan 01 DI-7).
- Drug dictionary source and licence for brand → generic mapping (AI Plan 01 DI-13).
- ABDM/NRCeS FHIR implementation-guide version (AI Plans 03, 07).
- ICMR AI-ethics guideline edition (AI Plan 06 §10.3).

**Model and library choices (benchmark/licence):**
- PaddleOCR-VL vs DeepSeek-OCR scores — benchmark on our own gold set.
- Licences and on-prem availability: IndicTrans-family / Sarvam / IndicASR / Indic TTS / MedASR; Bhashini data-handling terms; multilingual reranker; prompt-injection classifier; Presidio version.
- shadcn/ui CLI default (Base UI vs Radix) — sources disagree; check at `shadcn init`.
- Sonner and Vaul maintenance status; `next-intl` (or alternative) for Next 16.
- OKLCH browser-support percentage (minor).

---

## 8. Caveats

- **Illustrative numbers:** the cost model (≈ ₹0.27 GPU compute per report), RCV worked example, alert-rate and false-alarm targets are tagged `[ASSUMPTION]` and must be replaced by measurements.
- **Secondary sources:** several 2026 facts (React 19.3 ViewTransition stability, Firefox 159 scroll-driven animations, Motion bundle sizes, MedGemma 27B versions) come from aggregators.
- **No code verification of plans:** the plans describe a backend that does not exist yet; DDL, endpoints and code sketches are designs, not tested code.
- **DESIGN.md vs code drift is intentional and temporary:** DESIGN.md v1.1 holds corrected values; `frontend/src/app/globals.css` still holds v1.0 values until §5 is applied.

---

## 9. How to Re-Verify the Docs

The checks were run with throwaway scripts in the session scratchpad (not committed). To repeat them:

- **Links & anchors:** walk every `*.md` (excluding `.agents/`, `node_modules/`), resolve relative links, and compare `#fragments` against GitHub-style heading slugs (lowercase; drop characters that aren't letters, numbers, marks, `-`, `_` or spaces; spaces → `-`). Expected result: 0 problems.
- **Mermaid:** extract each ```` ```mermaid ```` block and render with `@mermaid-js/mermaid-cli` (`mmdc`) using the pre-installed Chromium (`/opt/pw-browsers/chromium`, `--no-sandbox`). Expected result: 31 diagrams, 0 failures. Watch for: semicolons in sequence-diagram messages and unquoted parentheses in edge labels — both broke diagrams before this pass.

---

## 10. Where to Start Reading

- **Everyone:** [docs/README.md](./docs/README.md) → [README §Project Status](./README.md#project-status)
- **AI work:** [AI/ML Strategy](./docs/ai-ml/00-AI-ML-Strategy-and-Roadmap.md) → the relevant plan
- **Frontend work:** [DESIGN.md](./DESIGN.md) → [Design Plan 02 §2 audit](./docs/design/02-Design-System-v2-Implementation-Plan.md#2-current-state-audit-18-nov-2026) → Design Plans 03–04
- **AI coding agents:** [AGENTS.md](./AGENTS.md)
