# MediChain — Project Context

> **As of:** 28 Nov 2026 (`master` at `314f21e`) · **For:** anyone (human or agent) who needs the whole picture in one read.
> Binding rules are in [AGENTS.md](../AGENTS.md); this file only summarises. Where they disagree, AGENTS.md wins.

---

## 1. What it is, in three sentences

MediChain is a patient-owned vault for lab reports that **reads the values out of each report**, **charts them over time**, and lets the patient **share chosen reports with a doctor for a fixed window** with a tamper-evident access log. Each confirmed report's fingerprint (a salted commitment, never PHI) is written to a small Solidity registry so anyone can later prove the file wasn't changed. It targets Indian chronic-care patients (diabetes, renal, cardiac, thyroid) and positions itself as a trust and clinician-synthesis layer on top of ABDM, not a competitor to it.

Non-goals: no diagnosis, dosing or drug-interaction advice, no patient-facing risk prediction, no health data on chain.

---

## 2. Repository map

| Path | What it is |
|:---|:---|
| `frontend/` | Next.js 15.5 App Router, React 19, Tailwind 3.4, Motion (landing only), lucide-react. Vitest + Testing Library + axe-core |
| `backend/` | FastAPI, Pydantic v2, SQLAlchemy 2 async, Alembic, PyJWT, `cryptography`, web3.py, pdfplumber. pytest. Managed with `uv` |
| `contracts/` | Hardhat 3 project: `src/DocumentRegistry.sol`, its tests, and the exported `DocumentRegistry.json` (ABI + bytecode the API loads) |
| `docs/` | All long-form docs: `foundation/` (PRD, Tech Spec, plans), `ai-ml/` (8 plans), `design/` (6 plans), `reference/` (blueprint PDF, design handoffs). Map: [docs/README.md](./README.md) |
| `med.cmd` | One-command local demo launcher (batch + Python polyglot). Run `med` from the root |
| `README.md`, `AGENTS.md`, `DESIGN.md`, `PRODUCT.md`, `handoff.md` | The only docs allowed at the root (Impeccable reads DESIGN/PRODUCT there) |
| `.agents/skills/impeccable/`, `.impeccable/`, `.codex/hooks.json` | Impeccable design-quality tooling; the hook runs on every Edit/Write and on Stop |
| `.claude/launch.json` | Preview config: `frontend` dev server on port 3000 |
| `DNA strand landing page animation/` | Raw design handoff (with a foreign "Classical" design system bundle). The adapted version lives in `frontend/src/lib/helix.ts` + `HelixBand.tsx`; see §9 |

CI: `.github/workflows/ci.yml` runs the contract and backend tests (not the frontend's).

---

## 3. Architecture (as built)

```mermaid
flowchart LR
    FE["Next.js frontend\n/ · /dashboard · /doctor"] -->|"Bearer JWT\n/api/v1"| API["FastAPI app\n(app/main.py)"]
    API --> POL["core/policy.py\ncan_read() — single gate"]
    POL --> AUD["modules/audit.py\nhash-chained access_events"]
    API --> CRY["core/crypto.py\nAES-256-GCM per file, DEK wrapped by MASTER_KEK"]
    CRY --> ST["core/storage.py\nSupabase Storage or ./storage"]
    API --> DB[("SQLite (dev/tests)\nPostgres (prod target)")]
    API --> CH["core/chain.py + modules/chain.py\nrelayer → DocumentRegistry"]
    CH --> EVM["Local Hardhat node (med) or in-process EVM\nor Polygon Amoy (not yet deployed)"]
```

**Request flow for a patient report:** upload (magic-byte type check, ≤ 15 MB, optional `X-Content-SHA256`) → encrypt and store → rule-based extraction of text PDFs into `observations` (`proposed`, some `needs_review`) → patient reviews/corrects (`PATCH /observations/{id}`, old value kept in `observation_revisions`) → `POST /documents/{id}/confirm` (refused 409 while anything needs review) marks values `confirmed` and registers `keccak256(sha256 ‖ salt)` on chain → confirmed values feed analytics, the doctor summary and the assistant.

### Backend layout (`backend/app/`)

| Module | Responsibility |
|:---|:---|
| `main.py` | App factory: routers under `/api/v1`, CORS, `X-Request-ID`, error envelope `{error:{code,message,request_id}}`. Validation errors echo field names only (no PHI) |
| `dev.py` | Demo-only `POST /dev/token`, fixed demo users, local-chain redeploy and replay at startup. Refused unless the DB is SQLite |
| `core/config.py` | `Settings` from env (`pydantic-settings`) |
| `core/security.py` | Supabase JWT verification (HS256 secret or JWKS); role only from `app_metadata.role`, anything else → `patient` |
| `core/policy.py` | `can_read`, `readable_document`, `readable_scope`, `consent_status`. Missing and not-yours both return the same 404 |
| `core/crypto.py` | Envelope encryption; the commitment salt is wrapped the same way |
| `core/storage.py` | Ciphertext put/get (Supabase when `SUPABASE_SERVICE_KEY` is set) |
| `core/chain.py` | Commitment, contract deploy/load, chain client |
| `modules/auth.py` | Session exchange, `GET/PATCH /me` |
| `modules/documents.py` | Upload, list, metadata, original file (`Cache-Control: no-store`) |
| `modules/consents.py` | Grant (≤ 90 days, all or listed reports), revoke, list, access log with `chain_intact`, doctor's patient/document lists |
| `modules/audit.py` | Append + verify the per-patient hash chain (Postgres advisory lock; SQLite write lock) |
| `modules/extraction.py` | Rule catalogue (`CATALOG`), range parsing, flags, review rules, observation PATCH |
| `modules/analytics.py` | Series, compare, RCV significance, doctor one-page summary |
| `modules/assistant.py` | Rules-only assistant: red flags → refusals → canned cited answers |
| `modules/chain.py` | Confirm-and-register, verification read-back |
| `db/models.py` | Single source of truth for the schema; `tests/test_migrations.py` fails on drift |

### Data model (`backend/app/db/models.py`, migrations `0001`–`0006`)

| Table | Key points |
|:---|:---|
| `users` | `id` = Supabase `sub`; `role` ∈ patient/doctor/lab/admin |
| `documents` | Plaintext `sha256`, `storage_key`, wrapped `enc_dek`, `iv`, `salt_enc`, `commitment`; `status` (uploaded → registered / registration_pending); `extraction_status` (proposed / manual / failed) |
| `access_events` | Append-only; `event_hash = sha256(prev_hash ‖ canonical(event))` per patient |
| `consents`, `consent_documents` | Grantee, purpose, `all_documents` or a list, `starts_at`/`expires_at`/`revoked_at` |
| `chain_registrations` | One per document: network, contract, tx, block, time |
| `observations` | Analyte, value, unit, printed range, flag, `observed_at`, page + bbox, `status`, `needs_review`, `model_run_id` (reserved for R5) |
| `observation_revisions` | Every prior value with reason and actor |

### API routes (all under `/api/v1`)

Full table with who-can-call in [backend/README.md](../backend/README.md#routes-so-far). Summary:

- **Auth:** `POST /auth/session/exchange`, `GET|PATCH /me`
- **Documents:** `POST|GET /documents`, `GET /documents/{id}`, `GET /documents/{id}/file`, `GET /documents/{id}/extraction`, `PATCH /observations/{id}`
- **Chain:** `POST /documents/{id}/confirm`, `GET /documents/{id}/verification`
- **Consent & audit:** `POST|GET /consents`, `DELETE /consents/{id}`, `GET /access-log`, `GET /doctor/patients`, `GET /doctor/patients/{id}/documents`
- **Analytics:** `GET /analytics/series`, `/analytics/compare`, `/analytics/significance`, `GET /doctor/patients/{id}/summary`
- **Assistant:** `POST /assistant/query` (question never stored or logged)
- **Dev only:** `POST /dev/token` (`DEV_LOGIN=true`)

### Smart contract (`contracts/src/DocumentRegistry.sol`)

v2. Owner-managed `registrars` (the owner only sets them); `register(bytes32 commitment)` and `anchorRoot(bytes32 root)` are registrar-only and reject zero and duplicates, so a root keeps its first timestamp; `verify(commitment)` view; `verifyInclusion(leaf, proof, root)` pure Merkle check ([plan 06 §5.1](foundation/06-Blockchain-Implementation-Plan.md)). Events: `RegistrarSet`, `Registered`, `RootAnchored`. No PHI, identities or consent on chain. Tested with Hardhat (`cd contracts && npm test`); after editing, run `npm run export-artifact` (a test fails if the JSON is stale).

### Frontend layout (`frontend/src/`)

| Path | What |
|:---|:---|
| `app/(marketing)/` | Landing page `/` (editorial art direction, real in-browser SHA-256 tamper test, privacy helix) |
| `app/dashboard/` | Patient dashboard: masthead with latest HbA1c, trend chart, reports ledger, upload, review-and-seal, receipts drawer, sharing + access log |
| `app/doctor/` | Doctor view: patient list, access banner, Summary tab (`TrendSheet`, values open the source PDF page via `SourceDialog`), Reports tab |
| `components/` | Dashboard components (`Header`, `HeroTrajectory`, `ReportList`, `ReportDropzone`, `ReportDetailModal`, `ReviewValues`, `ReceiptDrawer`, `DoctorAccessCard`, `Toast`, `CopyButton`) and `marketing/` |
| `lib/` | Pure, tested logic: `api.ts` (client + JSON → view mapping), `trend.ts`, `consent.ts`, `range.ts`, `specimen.ts`, `helix.ts`, `sha256.ts`, `motion.ts` |
| `data/mockData.ts` | Synthetic data used when `NEXT_PUBLIC_API_URL` is unset |
| `types/index.ts` | View types (`LabReport`, `BiomarkerPoint`, `CryptographicReceipt`, …) |

**Two data modes:** `NEXT_PUBLIC_API_URL` unset → mock data; set → the dashboard signs in as the demo patient and `/doctor` as the demo doctor via `/dev/token`. There is no real sign-in UI yet.

---

## 4. Running it

**Everything at once (recommended):**

```powershell
.\med.cmd
```

Needs `uv`, Node 20+ and npm (Node 22.13+ for the Hardhat chain; older uses the in-process one). It frees ports 3000/8000/8545, writes a local-only `backend/.env` if missing (SQLite, random `SUPABASE_JWT_SECRET` and `MASTER_KEK`, `DEV_LOGIN=true`, `CHAIN_RPC_URL=memory`), installs deps, starts a Hardhat node and deploys the registry (writing the chain settings into `backend/.env`; your own are left alone), migrates, starts the API, seeds the demo, starts Next, and prints the URLs: `/dashboard`, `/doctor`, `/`, `http://localhost:8000/docs`.

**Separately:** backend per [backend/README.md](../backend/README.md#run); frontend with `cd frontend; npm install; npm run dev`.

**Demo data** (`backend/scripts/seed_demo.py`, all synthetic): patient *Asha Sharma (demo)* and doctor *Dr. Meera Rao (demo)* with fixed UUIDs; four lab reports, three confirmed and registered, one left with a misread value for the review step; 30-day access for the doctor. Re-running is a no-op; delete `medichain-dev.db` and `backend/storage/` to reset. A local chain forgets everything when it stops; the API redeploys and re-registers at startup, so tx hashes change after a restart.

**Tests:**

```powershell
cd backend; uv run pytest
```

```powershell
cd frontend; npm test
```

Backend: ~84 test functions across 14 files (in-memory SQLite, self-signed tokens, in-process EVM; the README's "94 tests" counts parametrised cases). Frontend: ~65 `it`/`test` cases across 11 files. Neither count was re-run for this document.

---

## 5. Environment variables

| Var | Where | Purpose |
|:---|:---|:---|
| `DATABASE_URL` | backend | `sqlite+aiosqlite:///./medichain-dev.db` locally; `postgresql+asyncpg://…` for Supabase |
| `SUPABASE_JWT_SECRET` / `SUPABASE_URL` | backend | One of them: HS256 secret or JWKS source |
| `MASTER_KEK` | backend | 32 random bytes, base64; wraps every file key and salt |
| `SUPABASE_SERVICE_KEY`, `STORAGE_BUCKET` | backend | Optional; else ciphertext goes to `./storage` |
| `CHAIN_RPC_URL`, `RELAYER_PRIVATE_KEY`, `REGISTRY_ADDRESS`, `CHAIN_NETWORK` | backend | Amoy registration; without the first three confirmed docs stay `registration_pending`. `memory` = in-process EVM |
| `CHAIN_ID`, `CHAIN_BLOCK_TIME_S`, `RPC_MAX_PER_MINUTE`, `ANCHOR_GAS_LIMIT`, `MAX_FEE_GWEI`, `CHAIN_CONFIRMATIONS` | backend | RPC budget and safety checks (`.env.example`); `31337` = local Hardhat node, SQLite only |
| `DEV_LOGIN` | backend | Enables `/dev/token`; refused unless SQLite |
| `CORS_ORIGINS` | backend | Defaults to `["http://localhost:3000"]` |
| `NEXT_PUBLIC_API_URL` | frontend `.env.local` | e.g. `http://localhost:8000/api/v1`; unset = mock data |
| `NEXT_PUBLIC_SITE_URL` | frontend | Sets `metadataBase` for link previews when present |

Secrets never go in code, fixtures or prompts.

---

## 6. What's built vs planned

| Area | Built | Planned / not yet |
|:---|:---|:---|
| Auth | Supabase token verification, role from `app_metadata`, demo tokens | Sign-in UI, ABHA (ABDM M1) |
| Records | Encrypted upload/download, policy gate, hash-chained audit | Rate limiting, `Idempotency-Key`, lab issuance, EIP-712 issuer signatures |
| Extraction | Rule-based, text PDFs only, 9 analytes (HbA1c, FBS/PPBS, creatinine, eGFR, TC/HDL/LDL, TG), human review + revisions | OCR / VLM (PaddleOCR-VL, Gemma), LOINC/UCUM mapping, workers (Arq/Redis) |
| Analytics | Series, compare, RCV significance (demo CVs, `[VERIFY]`), doctor summary JSON | Personal baselines, PDF export, lab comparability (`same_lab` is `null`) |
| Assistant | Rules-only: red flags (EN/HI/Hinglish), refusals, cited canned answers | LLM planner over typed tools — needs model gateway, `model_runs`, gold set first |
| Chain | Contract v2, budgeted chain client, verification route, local Hardhat node and in-process EVM | Amoy deployment, browser verifier (viem), audit-root anchoring job, registration retry worker |
| Frontend | Landing, patient dashboard, doctor view, review-and-seal, consents, access log | Compare views, assistant UI, significance lines on the doctor sheet, Tailwind v4 / DTCG tokens / shadcn (Design Plan 02) |
| Ops | CI for contracts and backend | Frontend in CI, Supabase Storage and Amoy tested against real services |

---

## 7. Rules that bite (condensed from AGENTS.md)

- **Every read** of documents/observations/summaries goes through `policy.py` and writes an `access_events` row in the same transaction, before data leaves.
- **No PHI** in logs, errors, analytics or prompts. SQLAlchemy runs with `hide_parameters`; aiosqlite and pdfminer DEBUG logs are silenced because they leaked values.
- **Synthetic data only** until AI Strategy §8.1 gates pass.
- **AI rules R1–R10:** numbers come from code (R1); every claim cites a source (R2); nothing reaches analytics unconfirmed (R3); every model call logs a `model_runs` row (R5); typed tools, never free-form SQL (R6); fall back to deterministic output (R10).
- **Work in vertical slices:** model + migration + endpoint + test, one commit each; tests first; update docs in the same change.
- **UI:** semantic tokens only (colours are RGB channels in `globals.css`), one primary action per screen, no card-in-card or KPI walls, 13 px minimum text, 44 px targets, icon + text for every state, `tabular-nums` for clinical numbers, no hashes/LOINC on the patient's main canvas, reduced-motion path for all motion.

---

## 8. Gotchas for whoever works here next

- SQLite returns naive timestamps: wrap with `policy.aware()`.
- SQLite needs the write lock before appending to the audit chain, or concurrent appends fork it (fixed in `audit.record`, covered by `tests/test_audit.py`).
- Changing a model without an Alembic revision fails `test_migrations.py`.
- `safe-pysha3` is overridden away in `pyproject.toml` (needs a C compiler); eth-hash uses pycryptodome.
- Gate commits on `uv run pytest` exit code, not piped output.
- The chart line draws with a clip-path wipe; don't switch back to `stroke-dasharray` (breaks on non-scaling strokes).
- `med.cmd` runs the repo's own `next` binary by path, since `npm run dev` can pick up a `next` in a parent folder.
- Next 15.5 warns that image `quality` 70/72 isn't in `images.qualities` (needed for Next 16; one-line `next.config.ts` fix).
- On Windows the Impeccable hook runs `.agents\skills\impeccable\scripts\impeccable.cmd`; address its findings rather than suppressing them.

---

## 9. Documentation drift spotted while writing this

These are inconsistencies in existing docs, listed so they can be fixed; this file does not change them.

- **README §4.1** still says the data layer is "Mock data in `frontend/src/data`" and AI/ML is "Not built", though the API, rule-based extraction and the rules-only assistant exist.
- **README status** says 32 frontend tests; the suite now has about 65 cases.
- **AGENTS.md §1** is dated 18 Nov and omits the `/doctor` route and `med.cmd`.
- **handoff.md §1c** says the DNA handoff's foreign design system was *not* committed, but `DNA strand landing page animation/` (including `_ds/…/_ds_bundle.js`) was added at the root in commit `40557a7`. It breaks the root-files rule; decide whether to delete it or move it under `docs/reference/design-handoffs/`.
- **handoff.md** header still describes the 19 Nov frontend branch; the backend sections (§1d) are the current ones.

---

## 10. Where to read next

| Question | Document |
|:---|:---|
| Plain-English explanation for non-engineers | [MediChain-Explained.md](./MediChain-Explained.md) |
| Product scope and requirements | [PRD](./foundation/02-PRD.md) |
| Technical design and target schema | [Tech Spec](./foundation/03-Tech-Spec.md) |
| Build order | [Implementation Plans](./foundation/04-Implementation-Plans.md) |
| AI rules, risk tiers, model strategy | [AI/ML Strategy](./ai-ml/00-AI-ML-Strategy-and-Roadmap.md) |
| Design tokens and UI gates | [DESIGN.md](../DESIGN.md) |
| Backend run, routes and internals | [backend/README.md](../backend/README.md) |
| Last session's state | [handoff.md](../handoff.md) |
