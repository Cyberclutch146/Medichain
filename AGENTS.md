# AGENTS.md — Rules for AI Coding Agents

> Read this before changing anything in this repository. It condenses binding rules from the [README](./README.md), [DESIGN.md](./DESIGN.md), and [docs/ROADMAP.md](./docs/ROADMAP.md) (product, AI rules and plan). Where this file and another document disagree, raise it — don't guess.

---

## 1. Repository Reality (18 Nov 2026)

- **Exists:** `frontend/` — Next.js 15.5 App Router, React 19, Tailwind CSS 3.4, `lucide-react`. Landing page (`/`) on static synthetic data. The patient dashboard (`/dashboard`) and doctor view (`/doctor`) always read the API (`frontend/src/lib/api.ts`, `NEXT_PUBLIC_API_URL`, default `http://localhost:8000/api/v1`); there is no mock mode. For the demo sign-in buttons set `NEXT_PUBLIC_DEV_LOGIN=true` in the frontend and `DEV_LOGIN=true` in the backend. `frontend/src/data/mockData.ts` now serves tests only. Tests: Vitest + Testing Library + axe-core (`cd frontend && npm test`); logic lives in `frontend/src/lib/` (`trend.ts`, `consent.ts`, `specimen.ts`).
- **Exists (backend):** `backend/` FastAPI API with auth, users, encrypted documents, policy gate, consent, hash-chained `access_events`, and chain registration; `contracts/` is a Hardhat 3 project (`src/DocumentRegistry.sol`, v2, not yet deployed; tests `cd contracts && npm test`) that exports `contracts/DocumentRegistry.json`, which the backend loads. `backend/app/core/chain.py` owns every RPC call (counted, rate-limited, cached; plan 06 §4); nothing else in `app/` or `scripts/` imports web3. Run `cd backend && uv run pytest` (`tests/test_hardhat.py` needs `npm run node`, else it is skipped). Local demo: `DEV_LOGIN=true`, `CHAIN_RPC_URL=memory`, then `scripts/seed_demo.py` (backend README). Extraction is rule-based for text PDFs only (observations with review and revisions). Analytics: series, compare, significance (RCV, demo CVs) and the doctor's one-page summary over confirmed values. Model calls all go through `core/gateway.py`, which records `model_runs` and by default refuses patient data (`PHI_APPROVED_PROVIDERS` is empty; `:free` models never get it). Three features use it, all off until configured: OCR for scans (`AI_ENDPOINT_URL`), a Gemini upload classifier (`DOCUMENT_CLASSIFIER_ENABLED`) and an OpenRouter answer mode for the assistant (`OPENROUTER_API_KEY`). **Approving a provider sends patient files to it.** Without them the assistant is rules-only (red flags, refusals, cited answers). No gold set or CI metric exists yet (R8). Not built yet: the narrative brief, workers.
- **CI:** `.github/workflows/ci.yml` runs the contract and backend tests, and the frontend's `npm test`, `tsc --noEmit` and `next build`. See [TECHNICAL §10](./docs/TECHNICAL.md#10-running-testing-and-ci).
- **Docs:** three files in `docs/`: [STATUS.md](./docs/STATUS.md) (plain-English status; start here), [TECHNICAL.md](./docs/TECHNICAL.md) (how the code works) and [ROADMAP.md](./docs/ROADMAP.md) (product, rules, plan); `docs/reference/` keeps the blueprint PDF. Only README, AGENTS, DESIGN and PRODUCT stay at the root (Impeccable reads DESIGN.md and PRODUCT.md there). Update the affected doc in the same change as the code. The detailed plans these replaced are in git history at `a3a83e4`.

## 2. How to Work

1. **Vertical slices only:** one functional slice per change (e.g. model + migration + endpoint + test). Never "build the app" in one pass.
2. **Tests or contract first**, then implementation.
3. **Preserve documentation integrity:** keep existing comments, docstrings and `[FACT]` / `[ASSUMPTION]` / `[VERIFY]` tags; update docs in the same change when behaviour changes.
4. **One slice = one commit** with a descriptive message.

## 3. Security & Privacy (non-negotiable)

1. **Never bypass policy:** every read of documents, observations, briefs or chunks goes through `policy.py:can_read()` and writes an `access_events` row.
2. **No PHI in logs**, error messages, analytics or prompts sent to non-approved providers.
3. **No real patient data** anywhere until the gates in [ROADMAP §5.5](./docs/ROADMAP.md#55-ai-and-ml-planned-none-built) are passed. Use synthetic data.
4. **Free-tier LLM/API providers receive `synthetic` data only** — enforced by the model gateway's `data_class` policy ([ROADMAP §5.5](./docs/ROADMAP.md#55-ai-and-ml-planned-none-built)).
5. **Keep smart contracts minimal:** no PHI, no identities, no consent logic on-chain. Commitments, issuer registry and audit roots only.
6. Secrets live in environment variables / KMS — never in code, fixtures or prompts.

## 4. AI/ML Rules (R1–R10 summary)

| Rule | In one line |
|:---|:---|
| R1 | Numbers come from deterministic code; models only phrase facts they are given |
| R2 | Every generated claim cites an observation or `(document, page, bbox)`; citations verified before display |
| R3 | Nothing enters analytic storage without human confirmation when below threshold or a rule fires |
| R4 | PHI routing enforced in code via `data_class` |
| R5 | Every model call writes a `model_runs` row |
| R6 | Assistants use typed, policy-checked tools — **never free-form SQL** |
| R7 | Forensic/anomaly outputs are signals with evidence, never verdicts |
| R8 | No AI feature ships without a gold set, metric and CI threshold |
| R9 | Clinician-only outputs stay clinician-only until clinical sign-off |
| R10 | On model failure, fall back to deterministic output or hide the feature |

**Never build:** diagnosis, dosing advice, drug-interaction advice, or patient-facing risk prediction/forecasting.

## 5. UI Rules (from DESIGN.md)

- Use **semantic tokens** only; no raw hex in components.
- **One primary action per screen.** No card-in-card. No KPI tile walls. No gradient text, glass, sparkle "AI" icons, or tracked uppercase eyebrows (sole exception: emergency urgency card header).
- `font-mono` only for real code/hashes; `tabular-nums` for clinical numbers and dates.
- No developer plumbing (hashes, gas, LOINC codes) on the patient's main canvas — receipts live in the drawer.
- Every state has icon **and** text; never colour alone. Minimum text size 13px; touch targets ≥ 44px.
- Motion follows [DESIGN.md § Motion](./DESIGN.md#motion): tokens only, real events only (no fake progress timers outside demo routes), reduced-motion path required.
- The Impeccable hook (`.codex/hooks.json`) runs on edits — address its findings rather than suppressing them.

## 6. Definition of Done (any slice)

- [ ] Tests added and passing; consent-matrix tests updated if an endpoint changed.
- [ ] No PHI in logs (log-capture test where relevant).
- [ ] Accessibility: keyboard path works; axe clean for new UI.
- [ ] Docs updated (README/Tech Spec/plan) if behaviour or contracts changed.
