# MediChain AI — Documentation Map

> **Last updated:** 19 November 2026
> Start with the [project README](../README.md) for the overview. This page tells you which document answers which question, and in what order to read them.

---

## 1. Reading Order

| If you are… | Read in this order |
|:---|:---|
| **New to the project** | [README](../README.md) → [Deep Analysis](./foundation/01-Deep-Analysis.md) → [Pros & Cons](./foundation/pros-and-cons.md) → [PRD](./foundation/02-PRD.md) |
| **Building the backend / AI** | [Tech Spec](./foundation/03-Tech-Spec.md) → [Implementation Plans](./foundation/04-Implementation-Plans.md) → [AI/ML Strategy](./ai-ml/00-AI-ML-Strategy-and-Roadmap.md) → the relevant AI plan |
| **Building the frontend** | [PRODUCT.md](../PRODUCT.md) → [DESIGN.md](../DESIGN.md) → [Design-context.md](./foundation/Design-context.md) → [Design Research](./design/01-UI-Design-Systems-Research.md) → Design Plans 02–04 |
| **An AI coding agent** | [AGENTS.md](../AGENTS.md) first, always |
| **Reviewing compliance / safety** | [Tech Spec §5](./foundation/03-Tech-Spec.md#5-encryption--file-storage) → [Implementation Plans §9](./foundation/04-Implementation-Plans.md#9-subsystem-plan-5-security--compliance) → [AI Plan 06 §10](./ai-ml/06-MLOps-Evaluation-and-Governance.md#10-governance) |

---

## 2. Document Catalogue

### 2.1 Foundation (`docs/foundation/`, `docs/reference/`, and the four root files)

| Document | Answers | Status |
|:---|:---|:---|
| [README.md](../README.md) | What is MediChain, how is it built, how do I run it? | Living |
| [CONTEXT.md](./CONTEXT.md) | The whole as-built picture in one read: layout, architecture, routes, schema, env, built vs planned, gotchas, doc drift | 28 Nov 2026 snapshot |
| [01-Deep-Analysis.md](./foundation/01-Deep-Analysis.md) | What did the 44-page blueprint conclude? | Reference (v1.0) |
| [02-PRD.md](./foundation/02-PRD.md) | What are we building, for whom, and how do we measure it? | v1.1 |
| [03-Tech-Spec.md](./foundation/03-Tech-Spec.md) | How does the system work technically? | v1.1 |
| [04-Implementation-Plans.md](./foundation/04-Implementation-Plans.md) | In what order do we build it? | v1.1 |
| [05-Core-Features-Plan.md](./foundation/05-Core-Features-Plan.md) | What turns the demo into a product: real user database, then the four differentiating features | Proposal (28 Nov 2026) |
| [06-Blockchain-Implementation-Plan.md](./foundation/06-Blockchain-Implementation-Plan.md) | Contract v2 on a local Hardhat chain, an RPC-frugal chain client, Merkle-batched anchoring with a worker, session caching | Phases 1–2 built; the rest proposal (28 Nov 2026) |
| [pros-and-cons.md](./foundation/pros-and-cons.md) | What is weak or missing in the plan? | Living critique |
| [PRODUCT.md](../PRODUCT.md) | Product brief for design tooling (Impeccable schema) | Living |
| [DESIGN.md](../DESIGN.md) | **Source of truth** for tokens, typography, gates | v1.4 |
| [Design-context.md](./foundation/Design-context.md) | Why the UI is quiet and user-first | Reference |
| [AGENTS.md](../AGENTS.md) | Rules for AI coding agents working in this repo | Living |
| [handoff.md](../handoff.md) | State of the work at the end of the last session, for the next agent | Living |
| [MediChain_AI_Blueprint.pdf](./reference/MediChain_AI_Blueprint.pdf) | Original 44-page research blueprint | Archived source |

### 2.2 AI/ML expansion (`docs/ai-ml/`)

| # | Plan | Capabilities | Phase |
|:---:|:---|:---|:---|
| 00 | [AI/ML Strategy & Roadmap](./ai-ml/00-AI-ML-Strategy-and-Roadmap.md) | Rules R1–R10, risk tiers, 34-capability catalogue, prioritisation, architecture, model strategy | — |
| 01 | [Document Intelligence v2](./ai-ml/01-Document-Intelligence-v2.md) | Capture gate, classifier, layout IR, pointer-based extraction, crop re-read, conformal confidence, LOINC/UCUM, Rx parsing | Beta |
| 02 | [Longitudinal Biomarker Intelligence](./ai-ml/02-Longitudinal-Biomarker-Intelligence.md) | Reference Change Value, personal baselines, trends, derived metrics, reminders | Hackathon+ → Beta |
| 03 | [Clinician Copilot & Pre-Consult Brief](./ai-ml/03-Clinician-Copilot-and-Pre-Consult-Brief.md) | Verified cited brief, since-last-visit, medication timeline, IPS export | Hackathon+ → Vision |
| 04 | [Patient Assistant, Multilingual & Voice](./ai-ml/04-Patient-Assistant-Multilingual-Voice.md) | Typed-tool RAG, glossary, Hindi translation, voice, red flags, NL consent drafting | Hackathon+ → Vision |
| 05 | [Trust, Safety & Security ML](./ai-ml/05-Trust-Safety-and-Security-ML.md) | Trust ladder, PDF forensics, template fingerprinting, audit anomalies, injection defence, de-identification | Hackathon+ → Vision |
| 06 | [MLOps, Evaluation & Governance](./ai-ml/06-MLOps-Evaluation-and-Governance.md) | Model gateway, PHI routing, registry, gold sets, CI gates, cost model, CDSCO/SAHI/BODH alignment | Continuous |
| 07 | [Issuer & Lab Intelligence](./ai-ml/07-Issuer-and-Lab-Intelligence.md) | Pre-issuance QA, delta checks, LIS mapping, FHIR bundles | Beta → Vision |

### 2.3 Design (`docs/design/`)

| # | Document | Contents |
|:---:|:---|:---|
| 01 | [UI Design Systems Research](./design/01-UI-Design-Systems-Research.md) | Survey of NHS, GOV.UK, UX4G, Carbon, Primer, Material 3 Expressive, Liquid Glass, shadcn/Base UI; DTCG tokens; motion libraries; animated collections audit; **contrast audit of current tokens** |
| 02 | [Design System v2 Implementation Plan](./design/02-Design-System-v2-Implementation-Plan.md) | Current-state audit (11 findings), token architecture, Tailwind v4 migration, fonts, component inventory, SealBadge v2, i18n, quality gates |
| 03 | [Motion & Animated Components Plan](./design/03-Motion-and-Animated-Components-Plan.md) | Motion thesis, tokens, "The Seal" focal storyboard, per-component specs, library choices, performance & reduced-motion testing |
| 04 | [AI Interaction Patterns](./design/04-AI-Interaction-Patterns.md) | Provenance, citations, verbal confidence, significance line, streaming, refusals, urgency cards, trust ladder, anomaly alerts, consent drafting |
| 05 | [Frontend Audit Remediation Plan](./design/05-Frontend-Audit-Remediation-Plan.md) | 12 commit-sized slices that close every finding from the 19 Nov 2026 Impeccable, taste-lens and Ponytail audits; decisions D-A–D-E; full traceability table |
| 06 | [Motion Audit & Component Build Plan](./design/06-Motion-Audit-and-Component-Build-Plan.md) | As-built motion audit (Before/After), CSS-only dashboard motion components M0–M10 tied to Plan 05 slices, departures from Plan 03, deferred event-driven motion |

### 2.4 Design tooling (`.impeccable/`, `.agents/`)

| Path | Purpose |
|:---|:---|
| `.impeccable/surfaces/` | Surface briefs (direction contracts) for landing and dashboard |
| `.impeccable/critique/` | Dated critique snapshots |
| `.agents/skills/impeccable/` | Impeccable design skill (references, scripts) used by the PostToolUse hook in `.codex/hooks.json` |

---

## 3. Conventions

- **Tags:** `[FACT]` (verified, source listed), `[ASSUMPTION]` (planning assumption), `[VERIFY]` (re-check against a primary source before relying on it).
- **IDs:** Functional requirements `FR-xx` (PRD); AI capabilities `DI-/LB-/CC-/PA-/TS-/IL-` (AI Strategy §4); design decisions `D1–D10` (Design Research §9); AI rules `R1–R10`.
- **Links:** relative Markdown links only (they render on GitHub and in editors).
- **Dates:** "18 Nov 2026" style; versions bump on substantive change with a changelog entry below.

---

## 4. Documentation Changelog

| Date | Change |
|:---|:---|
| 28 Nov 2026 | Plan 06 phase 2: budgeted chain client, local Hardhat chain in `med`, separate owner and relayer keys, CI workflow |
| 28 Nov 2026 | Plan 06 phase 1: Hardhat 3 project in `contracts/`, DocumentRegistry v2; backend README, CONTEXT, Tech Spec §9.2, README and AGENTS.md updated |
| 28 Nov 2026 | Added `foundation/06-Blockchain-Implementation-Plan.md`: Hardhat, contract v2, RPC budget, Merkle batching |
| 28 Nov 2026 | Added `foundation/05-Core-Features-Plan.md`: user-database foundation and differentiating features |
| 28 Nov 2026 | Added `CONTEXT.md`, a one-read project context snapshot |
| 21 Nov 2026 | Doctor's view: patients, cited one-page summary, shared reports; access-log chain fix for SQLite |
| 21 Nov 2026 | Review, correct and confirm a report's values from the dashboard |
| 21 Nov 2026 | Patient dashboard reads and writes the local API (mock data stays the default) |
| 20 Nov 2026 | Local demo: dev sign-in, in-memory chain and a seed script |
| 20 Nov 2026 | Backend slice 9: rules-only assistant with red flags, refusals and cited answers |
| 20 Nov 2026 | Backend slice 8: RCV significance of a change (demo CVs) |
| 20 Nov 2026 | Backend slice 7: doctor one-page summary of confirmed values with sources |
| 20 Nov 2026 | Backend slice 6: analytics series and compare over confirmed values |
| 20 Nov 2026 | Backend slice 5: rule-based extraction of text PDFs into reviewed, revisable observations |
| 20 Nov 2026 | Backend slices 1–4 built in `backend/` (auth and users, encrypted documents with policy gate and audit chain, consent, chain registration) and `contracts/DocumentRegistry.sol`; README, AGENTS.md and Tech Spec §9.2 note the as-built contract and tooling |
| 19 Nov 2026 | Repository tidy: foundation docs moved to `docs/foundation/`, the blueprint PDF to `docs/reference/`; all links rewritten and checked; README rewritten for the current state |
| 19 Nov 2026 | Implemented Plan 05 Slices 0–10 and Plan 06 M0–M10 in `frontend/`; DESIGN.md → v1.3; Plan 03 → v1.1 (exit easing, no NumberFlow); README and AGENTS.md note the new Vitest suite |
| 19 Nov 2026 | Added Design Plan 06, the Motion Audit & Component Build Plan: audit of current motion and a build order for the motion components the prototype can add now, departing from Plan 03 on exit easing, NumberFlow and `layoutId` |
| 19 Nov 2026 | Added Design Plan 05, the Frontend Audit Remediation Plan, merging the Impeccable audit (11/20), the taste-lens review and the Ponytail audit (19 findings) into ordered slices |
| 18 Nov 2026 | Landing page rebuilt (`frontend/src/app/(marketing)`, `frontend/src/components/marketing`); DESIGN.md → v1.2 (Marketing Surface); Design Plan 03 §6 updated to the as-built landing motion |
| 18 Nov 2026 | Added `docs/ai-ml/` (8 documents) and `docs/design/` (4 documents); added `AGENTS.md`; PRD, Tech Spec and Implementation Plans → v1.1 with AI/ML expansion, schema fixes (`observed_at`, `observation_revisions`), new endpoints and design-system track; README updated with current-state vs planned structure, docs map, AI/ML and design sections; DESIGN.md → v1.1 with contrast-corrected tokens, motion tokens and AI content rules; fixed broken `file:///D:/…` blueprint links; fixed three pre-existing Mermaid syntax errors that broke the README architecture diagram and the Tech Spec registration sequence on GitHub; all 31 diagrams and every relative link/anchor validated |
| 14 Nov 2026 | Impeccable critique snapshot for the patient dashboard |
| 8 Nov 2026 | Deep Analysis, PRD, Tech Spec, Implementation Plans, Design-context v1.0 |
