# How MediChain works (technical reference)

> **As of 28 Nov 2026** (`master` at `a3a83e4`). This describes the code **as built**. Planned work is in [ROADMAP.md](./ROADMAP.md), and a plain-English summary is in [STATUS.md](./STATUS.md).
> **Binding rules** for anyone changing code are in [AGENTS.md](../AGENTS.md). **Design tokens and UI gates** come from [DESIGN.md](../DESIGN.md). If this file disagrees with either, they win.

---

## 1. Stack and repository map

| Path | What it is |
|:---|:---|
| `frontend/` | Next.js 15.5 (App Router), React 19, Tailwind CSS 3.4, `lucide-react`; Motion on the landing page only. Tests: Vitest 5 + Testing Library + axe-core |
| `backend/` | FastAPI, Pydantic v2, SQLAlchemy 2 (async) + Alembic, PyJWT, `cryptography`, web3.py 8, pdfplumber. Managed with `uv`. Tests: pytest, eth-tester/py-evm |
| `contracts/` | Hardhat 3 project: `src/DocumentRegistry.sol` (Solidity 0.8.24, optimizer 200 runs), its tests, and the exported `DocumentRegistry.json` (ABI + bytecode) that the backend loads |
| `med.cmd` | One-command local demo launcher: a Windows batch file and a Python script in one file |
| `.github/workflows/ci.yml` | CI: contract tests and type check, then backend tests against a Hardhat node. Not the frontend |
| `docs/` | Documentation |
| `.agents/skills/impeccable/`, `.impeccable/`, `.codex/hooks.json` | Impeccable design-quality tooling. Its hook runs on edits; fix its findings rather than suppressing them |
| `.claude/launch.json` | Preview servers: `frontend` (port 3000) and `chain` (port 8545) |

The only documents allowed at the root are README, AGENTS, DESIGN and PRODUCT; Impeccable reads DESIGN.md and PRODUCT.md there.

---

## 2. Architecture

```mermaid
flowchart LR
    FE["Next.js frontend\n/ · /dashboard · /doctor"] -->|"Bearer JWT\n/api/v1"| API["FastAPI (app/main.py)"]
    API --> POL["core/policy.py\nthe single read gate"]
    POL --> AUD["modules/audit.py\nhash-chained access_events"]
    API --> CRY["core/crypto.py\nAES-256-GCM per file,\nkey wrapped by MASTER_KEK"]
    CRY --> ST["core/storage.py\nSupabase Storage or ./storage"]
    API --> DB[("SQLite (dev, tests)\nPostgres (production target)")]
    API --> CH["core/chain.py\nthe only RPC client"]
    CH --> EVM["Hardhat node (med) · in-process EVM\nor Polygon Amoy (not deployed)"]
```

**A report's journey:**
1. **Upload:** the type is checked by its first bytes (PDF, PNG or JPEG), up to 15 MB, with an optional `X-Content-SHA256` check.
2. **Store:** the file is encrypted and stored.
3. **Read:** text PDFs are read into `observations` (status `proposed`). Some are marked `needs_review`.
4. **Review:** the patient checks and corrects values (`PATCH /observations/{id}`); every earlier value is kept in `observation_revisions`.
5. **Confirm:** `POST /documents/{id}/confirm`, refused with 409 while anything still needs review. It marks the values `confirmed` (the human confirmation of AI rule R3) and registers `keccak256(sha256(file) ‖ salt)` on chain.
6. **Use:** only confirmed values feed analytics, the doctor's summary and the assistant.

---

## 3. Security model

| Concern | How it works |
|:---|:---|
| **Sign-in** | `core/security.py` verifies Supabase access tokens: a shared HS256 secret (`SUPABASE_JWT_SECRET`) or JWKS from `SUPABASE_URL`. The role comes **only** from `app_metadata.role` (`patient`, `doctor`, `lab`, `admin`); anything else maps to `patient`. Each request syncs the user row. |
| **Single read gate** | Every read of documents, observations, summaries or analytics goes through `core/policy.py` (`can_read`, `readable_document`, `readable_scope`, `consent_status`). It writes an `access_events` row **in the same transaction, before data leaves**. A missing document and someone else's document both return 404. Doctors read only what an active, unrevoked, unexpired consent covers. Admins have no document access. |
| **Encryption** | Each file gets a random 256-bit key (AES-256-GCM), wrapped with the patient's own key, as is the per-document commitment salt; each patient key (`user_keys`) is wrapped with `MASTER_KEK`, so deleting it crypto-shreds that patient. Storage only ever holds ciphertext. The original bytes are returned decrypted, with `Cache-Control: no-store`. To replace `MASTER_KEK`, stop the API and run `NEW_MASTER_KEK=… uv run python scripts/rotate_master_kek.py`, then set `MASTER_KEK` to the new key; it re-wraps the patient keys in one transaction. |
| **Visitor log** | `access_events` is append-only and hash-chained per patient: `event_hash = sha256(prev_hash ‖ canonical(event))`. Appends are serialised: Postgres uses an advisory lock, and SQLite takes the write lock first, because without it concurrent appends forked the chain. `GET /access-log` reports `chain_intact`. |
| **No PHI in logs** | SQLAlchemy runs with `hide_parameters`. The aiosqlite and pdfminer DEBUG logs are silenced because they leaked values. Validation errors echo field names only. The assistant never stores or logs the question. |
| **Demo guards** (`app/dev.py`) | `DEV_LOGIN`, `CHAIN_RPC_URL=memory` and `CHAIN_ID=31337` (a Hardhat node) are all refused unless the database is SQLite. A Hardhat default key is refused on any other chain id. An invalid relayer key is refused without echoing it. |
| **On chain** | Only salted commitments, Merkle roots and registrar addresses. No PHI, identities or consent logic (AGENTS.md §3.5). |

---

## 4. Data model (`backend/app/db/models.py`, migrations `0001`–`0006`)

| Table | Key columns and notes |
|:---|:---|
| `users` | `id` is the IdP `sub`; `role`, `email`, `full_name`, `phone`. `phone` is normalised (digits and `+`), unique among live accounts (`uq_users_phone_live`, migration `0019`), and set only from a verified source: the IdP's phone claim or a checked SMS code. Invites, lab reports and doctor grants are routed by it |
| `documents` | `patient_id`, `uploaded_by`, `title`, `category`, `doc_date`, `content_type`, `size_bytes`, plaintext `sha256`, `storage_key`, wrapped `enc_dek`, `iv`, wrapped `salt_enc`, `commitment`. `status`: `uploaded` → `registered`, or `registration_pending` after a chain failure. `extraction_status`: `proposed`, `manual` or `failed` |
| `access_events` | `ts`, `actor_id`, `patient_id`, `document_id`, `action`, `consent_id`, `prev_hash`, `event_hash` |
| `consents` + `consent_documents` | `grantee_id`, `purpose`, `all_documents` or a document list, `starts_at` / `expires_at` (at most 90 days) / `revoked_at` |
| `chain_registrations` | One per document: `network`, `contract`, `tx_hash`, `block`, `block_time` |
| `observations` | `analyte_code`, `value_num`, `value_text`, `unit`, printed `ref_text`, `ref_low` and `ref_high`, `flag`, `observed_at`, `method`, `confidence`, `source_page`, `bbox`, `status`, `needs_review`, `review_reason`, `user_corrected`, `model_run_id` (reserved for AI rule R5) |
| `observation_revisions` | Every earlier value, with `reason` and `actor_id` |

`tests/test_migrations.py` fails if a model changes without an Alembic revision. To add one: `uv run alembic revision --autogenerate -m "<what changed>"`. Planned tables (profiles, institutions, anchoring batches, `model_runs` and others) are listed in [ROADMAP.md §6](./ROADMAP.md#6-planned-data-model-changes).

---

## 5. API (all under `/api/v1`; full table in [backend/README.md](../backend/README.md#routes-so-far))

| Area | Routes | Who |
|:---|:---|:---|
| Auth | `POST /auth/session/exchange`, `GET`/`PATCH /me` (name only), `POST /auth/phone/send`, `/auth/phone/verify`, `/auth/phone/link` | Any signed-in user; role, id and phone are never editable through `PATCH /me`. `link` attaches a phone to a signed-in account once its SMS code checks out (409 if another live account holds it). At most 5 codes per number per hour, 200 across all numbers (it caps the SMS bill; both are counted before Twilio is called, so parallel requests can't pass them) and 5 guesses per code, each guess counted in one `UPDATE` before the compare; a code works once. Phone sign-in needs `PHONE_OTP_SECRET` |
| Account | `GET /me/export`, `DELETE /me` | The user. Export streams a zip of decrypted files and confirmed values. Delete destroys the user's key, documents, values, consents, profiles, memberships and access receipts (they hold the email and report titles), keeping only id-only audit rows; it is refused (409) while the user is the only manager of a dependant (a profile with no login) |
| Dependants | `DELETE /care/dependants/{patient_id}` | A managing caregiver. Erases the profile the same way `DELETE /me` does. Removing the only manage link with `DELETE /care/relationships/{id}` is refused (409), so no record is left that nobody can open |
| Labs | `GET /institutions` | Any signed-in user. Verified institutions only: unverified rows hold names patients typed |
| Documents | `POST`/`GET /documents`, `GET /documents/{id}`, `GET /documents/{id}/file` | Uploading and listing: the patient. Metadata and file: the owner, or a doctor with consent |
| Extraction | `GET /documents/{id}/extraction`, `PATCH /observations/{id}` | Read: owner or consented doctor. Correct: owner, in the expected unit, with a plausible value |
| Chain | `POST /documents/{id}/confirm`, `GET /documents/{id}/verification` | Confirm: owner. Verification (salt, commitment, transaction, live contract read): owner or consented doctor |
| Consent | `POST`/`GET /consents`, `DELETE /consents/{id}`, `GET /access-log` | Patient; doctors can list grants they received |
| Doctor | `GET /doctor/patients`, `/doctor/patients/{id}/documents`, `/doctor/patients/{id}/summary` | Doctor with an active consent |
| Analytics | `GET /analytics/series`, `/analytics/compare`, `/analytics/significance` | Owner, or doctor with consent (`patient_id` required for doctors) |
| Assistant | `POST /assistant/query` | Patient |
| Doctor notes | `POST`/`GET /doctor/patients/{id}/instructions`, `GET /instructions`, `GET /instructions/{id}/audio` | Write and list own notes: verified doctor with an active consent. Read: the patient, their caregivers, or the writing doctor while consent lasts. Voice notes are encrypted under the patient's key; account deletion removes the notes |
| Demo | `POST /dev/token` | Only when `DEV_LOGIN=true`. `AUTO_VERIFY_DOCTORS=true` approves every doctor application at once; like `DEV_LOGIN`, startup refuses it unless the database is SQLite |

**AI gate (`core/gateway.py`):** every model call names its real destination (`openrouter`, `gemini_api`, or `AI_GATEWAY_PROVIDER` for `AI_ENDPOINT_URL`) and model. Patient data goes out only to providers in `PHI_APPROVED_PROVIDERS` (empty by default), never to `:free` models; `local` (no network call) always may. `model_runs` records that provider and the model that answered. OCR always treats a patient's file as PHI; a malformed reading in its reply is skipped, and a confidence outside 0–1 counts as 0, so the value needs review. The classifier uses only `GEMINI_API_KEY`. When the upload classifier is not approved it is skipped and the upload kept.

**Conventions:** errors are `{"error": {"code", "message", "request_id"}}`, and every response carries `X-Request-ID`. Every read writes an audit row.

---

## 6. Features in detail

### 6.1 Extraction (`modules/extraction.py`)

- **Input:** PDFs with a text layer only. Scans and photos get `extraction_status: manual`.
- **Catalogue (`CATALOG`), 9 tests:**
  - HbA1c
  - fasting glucose and post-meal glucose
  - serum creatinine and eGFR
  - total, HDL and LDL cholesterol
  - triglycerides

  Each has aliases, a unit, sanity limits and two variation figures (CV_A and CV_I). The figures are **demo values** marked `[VERIFY]`.
- **Flag:** computed against the range **the lab printed** (`low`, `normal` or `high`); no printed range means no flag.
- **Needs review:** an unexpected unit, or a value outside the sanity limits (a likely misread). Each value carries `expected_unit`, the unit a correction must use.

### 6.2 Analytics (`modules/analytics.py`)

- **Series:** one test's confirmed values in date order, each with its range, flag and source. A doctor sees only shared reports.
- **Compare:** tests both reports share, with an exact decimal delta and direction. Tests in only one report are listed separately.
- **Significance:** a Reference Change Value (RCV) check of whether a change exceeds normal variation:
  - Symmetric: `RCV = Z·√2·√(CV_A² + CV_I²)`, with Z = 1.96.
  - Log-normal when CV_I is above 10%.
  - The output has fixed patient and clinician wording, and `comparability.same_lab: null`, because labs aren't stored yet.
- **Doctor summary:** per test, the latest confirmed value, the one before and the change, each citing its report and page. Lab-flagged tests come first. JSON only; no PDF yet.

### 6.3 Assistant (`modules/assistant.py`; rules, plus an optional model)

1. **Red flags:** English, Hindi and Hinglish phrases return an urgency card.
2. **Refusals:** dosing, medicine changes, diagnosis and other people's records get fixed wording.
3. **Answers:** canned answers built by code from confirmed values, each sentence citing its observations: latest value, change with RCV, and "what changed since ‹month›".
4. **Anything else:** example questions.
5. **Optional model (OpenRouter):** with `OPENROUTER_API_KEY` set and `openrouter` approved for patient data (see the AI gate above), the model reads confirmed values and up to 4 recent files; the gate is asked before any file is decrypted. A sentence is shown only if it cites a valid observation or document id (R2) and every number in it is written in a source it cites (R1). An image has no checkable text, so numbers read from one are never shown. The check does not catch a number taken from the wrong field of a cited source, or a wrong "higher" or "lower". when none remain, or the model is blocked or fails, the rules answer is given instead (R10), and the reason stays in the server log. The decrypted read is audited either way.

---

## 7. Blockchain

### 7.1 What is committed

`commitment = keccak256(sha256(file) ‖ salt)`, where the salt is 32 random bytes, stored wrapped. Anyone holding the file and the salt can recompute it and call `verify(commitment)`, with no need to trust the API.

### 7.2 Contract: `DocumentRegistry` v2 (`contracts/src/DocumentRegistry.sol`)

v2 is a new deployment, not an upgrade; its ABI is a superset of v1's.

| Member | Behaviour |
|:---|:---|
| `owner` (immutable) | A **cold** key. It only calls `setRegistrar(address, bool)` and `setIssuer(address, bool)`; removing the relayer is the emergency stop |
| `register(bytes32)` | Registrar-only. Reverts on zero (`ZeroCommitment`) or a duplicate (`AlreadyRegistered`). The backend calls it today, once per report |
| `registerSigned(bytes32, uint64 issuedAt, bytes sig)` | Anyone submits a lab's EIP-712 `SignedRegistration`; the signer must be an issuer or registrar (`NotIssuer`, `InvalidSignature`). The signer is recorded as registrar. Used by `POST /issuer/documents`; the API cannot allowlist labs itself (it holds no owner key) and answers 409 for an unlisted lab |
| `issuerOf(bytes32) → (address, uint64)` | The signing lab and its `issuedAt`, or zero for an unsigned registration |
| `verify(bytes32) → (bool, address, uint64)` | Read the registration |
| `anchorRoot(bytes32)` | Registrar-only. Reverts `ZeroRoot` or `AlreadyAnchored`, so a root's first timestamp is final. Emits `RootAnchored(root, registrar, timestamp)`. Called by `modules/audit.py` with each patient's audit-log head leaf (§7.3, kind `0x02`), at most once per 10 minutes and never twice for the same head |
| `roots(bytes32) → uint64` | More than 0 means anchored, at that block time |
| `verifyInclusion(leaf, proof[], root) pure` | Reference Merkle check (§7.3); costs nothing to call |

Measured gas: `anchorRoot` 48,295 and `register` 48,488; deployment 452,371.

### 7.3 Merkle encoding (v1; frozen once batching ships)

Already implemented in `verifyInclusion` and in the test vectors `contracts/test/merkle-vectors.json`:

- **Leaf:** `keccak256(0x00 ‖ kind ‖ payload)`.
  - `kind` `0x01` is a document; its payload is the commitment.
  - `0x02` is an audit-log head; its payload is the patient's latest `access_events.event_hash`, which already commits to every earlier event. `POST /access-log/anchor` anchors it as a single-leaf root; `GET /access-log` recomputes it and reads `roots(leaf)` (`anchor_intact` is `null` when the chain can't be asked).
  - `0x03` (consent receipt) and `0x04` (issuer status) are reserved.
- **Node:** `keccak256(0x01 ‖ min(a, b) ‖ max(a, b))`. Sorted pairs mean a proof is just the sibling list. The `0x00`/`0x01` prefixes stop a node posing as a leaf.
- **Leaf order:** deduplicated, then sorted by byte value.
- **Tree shape:**
  - an unpaired last node moves up unchanged and is never duplicated;
  - a single leaf is its own root, with an empty proof.

### 7.4 Chain client (`backend/app/core/chain.py`)

**It owns every RPC call.** Nothing else in `app/` or `scripts/` imports web3.

| Guard | Behaviour |
|:---|:---|
| One gate | Every request goes through `RpcGate`: counted by method, limited to `RPC_MAX_PER_MINUTE` (token bucket), and backed off with jitter on HTTP 429 or JSON-RPC `-32005` (up to 5 attempts). web3's call-adding middleware and its silent HTTP retries are off |
| One connection | One keep-alive connection per process, with a 10 s timeout |
| Checked once | The chain id (must equal `CHAIN_ID`) and the registry's code. A mismatch or missing contract stops startup; an unreachable RPC doesn't, and the checks run again before first use |
| Nonce | Tracked in memory. It is re-read only after "nonce too low", or after a receipt timeout, in case the transaction was dropped |
| Fees | One `eth_feeHistory` call, reused for 60 s. The tip is at least 30 gwei on Amoy `[VERIFY]` and 1 gwei elsewhere. Nothing is sent while the fee is above `MAX_FEE_GWEI` |
| Gas | Fixed at `ANCHOR_GAS_LIMIT` (63,000). Estimated once, then remembered, only if a transaction runs out |
| Receipts | Polled every `CHAIN_BLOCK_TIME_S`; the block time is read from the contract's event, with no `getBlock` call. A successful receipt without the event is an error (wrong `REGISTRY_ADDRESS`) |
| Page reads | The live read in `GET /verification` fails fast when the budget is used up (`on_chain: null`) instead of stalling the page |

**Measured on a Hardhat node:** an anchor with recently fetched fees makes 2 calls (send and receipt), plus 1 fee lookup when the fees are over 60 s old. The first anchor in a process makes 6 (adding chain id, code and nonce).

### 7.5 Networks, keys and deployment

| Setting | Network label | Notes |
|:---|:---|:---|
| `CHAIN_RPC_URL=memory` | `local-evm` | An EVM inside the API process (eth-tester); no Node needed |
| `CHAIN_ID=31337` | `hardhat-local` | `npm run node` in `contracts/`: a block every 2 s. Account #0 owns and #1 relays (both public keys). A fresh node puts the registry at `0x5FbDB2315678afecb367f032d93F642f64180aa3` |
| Anything else | `CHAIN_NETWORK` (default `polygon-amoy`) | Not deployed yet |

- **Local chains forget everything when they stop.** At startup the API redeploys the registry if it is gone, then re-registers locally registered reports, one transaction each. Records from other networks are never rewritten.
- **Deploying:** `scripts/deploy_contract.py` takes `OWNER_PRIVATE_KEY` and only `RELAYER_ADDRESS`. It refuses an owner equal to the relayer, Hardhat keys off chain 31337, and a chain id mismatch. It prints `CHAIN_ID` and `REGISTRY_ADDRESS`. `--local` deploys to a Hardhat node.
- **The API holds only `RELAYER_PRIVATE_KEY`.** A failed registration leaves the document `registration_pending`; confirming again retries. There is no background retry yet.

---

## 8. Frontend

| Path | What |
|:---|:---|
| `app/(marketing)/` | Landing page `/`: editorial design, the privacy helix |
| `app/dashboard/` | Patient app. Tabs: **Overview** (masthead with latest HbA1c, trend chart, upload, sharing strip, "Ask about your results"), **Reports**, **Doctor access**. Report sheet with range bars, review-and-seal, receipt drawer, original file, plain-language access log |
| `app/doctor/` | Doctor view: patient list, access banner, a **Summary** tab (`doctor/TrendSheet.tsx`; every value opens its source PDF at the cited page via `SourceDialog.tsx`) and a **Reports** tab |
| `components/` | `Header`, `HeroTrajectory`, `ReportList`, `ReportDropzone`, `ReportDetailModal`, `ReviewValues`, `ReceiptDrawer`, `DoctorAccessCard`, `PatientAssistantCard`, `Toast`, `CopyButton`; `marketing/` for the landing page |
| `lib/` | Pure, tested logic: `api.ts` (client, and JSON → view mapping), `trend.ts`, `consent.ts`, `range.ts`, `specimen.ts`, `sha256.ts` (with a hand-written fallback for plain-HTTP origins, where Web Crypto is missing), `helix.ts`, `motion.ts`, `assistant.ts` |
| `data/mockData.ts`, `types/index.ts` | Synthetic data, and view types |

**One data mode.** `/dashboard` and `/doctor` always read the API at `NEXT_PUBLIC_API_URL` (default `http://localhost:8000/api/v1`) and open on a sign-in card. With `NEXT_PUBLIC_DEV_LOGIN=true` (and `DEV_LOGIN=true` on the API) the card also offers the demo patient and demo doctor through `/dev/token`. Only the landing page uses static synthetic data. A network failure or a missing API route is shown as a plain sentence, not the browser's or FastAPI's raw text.

**Design essentials** (full rules in [DESIGN.md](../DESIGN.md)):
- **Look:** one visual system for both surfaces. Warm paper `#F6F4EE`, ink `#111827`, and one verdigris accent `#1F7A6D` on under 5% of the screen.
- **Type:** Source Serif 4 (headings and clinical numbers), IBM Plex Sans (interface), IBM Plex Mono (only real hashes and dates). Colours are RGB channels in `globals.css`; there is no raw hex in components.
- **Sizes:** text never below 13 px (`text-xs` is redefined to 13 px); touch targets at least 44 px; `tabular-nums` for clinical numbers.
- **States:** every state has an icon and text. No hashes, gas figures or LOINC codes on the patient's main canvas.
- **Motion:** tokens only; real events only (no fake progress timers); a reduced-motion path for everything. The dashboard's motion is CSS only: native `<dialog>` with `@starting-style`.

---

## 9. Configuration (backend `.env`, frontend `.env.local`)

| Variable | Purpose |
|:---|:---|
| `DATABASE_URL` | `sqlite+aiosqlite:///./medichain-dev.db` locally, or `postgresql+asyncpg://…` |
| `SUPABASE_JWT_SECRET` or `SUPABASE_URL` | Token verification: an HS256 secret, or the JWKS source |
| `MASTER_KEK` | 32 random bytes in base64; wraps every patient key. Rotate with `scripts/rotate_master_kek.py` |
| `PHONE_OTP_SECRET` | Required for Twilio phone sign-in: signs its session tokens. A random value of its own, never `MASTER_KEK` |
| `SUPABASE_SERVICE_KEY`, `STORAGE_BUCKET` | Optional; without them, ciphertext goes to `./storage` |
| `CHAIN_RPC_URL`, `RELAYER_PRIVATE_KEY`, `REGISTRY_ADDRESS`, `CHAIN_NETWORK` | Without the first three, confirmed reports stay `registration_pending`. `memory` means the in-process EVM |
| `CHAIN_ID` (80002), `CHAIN_BLOCK_TIME_S` (2), `RPC_MAX_PER_MINUTE` (60), `ANCHOR_GAS_LIMIT` (63000), `MAX_FEE_GWEI` (200), `CHAIN_CONFIRMATIONS` (0; for the future worker) | The RPC budget and safety checks; defaults in brackets |
| `DEV_LOGIN` | Enables `/dev/token`; SQLite only |
| `CORS_ORIGINS` | Defaults to `["http://localhost:3000"]` |
| `NEXT_PUBLIC_API_URL` | Frontend: defaults to `http://localhost:8000/api/v1` |
| `NEXT_PUBLIC_DEV_LOGIN` | Frontend: `true` shows the demo sign-in buttons |
| `NEXT_PUBLIC_SITE_URL` | Frontend: sets `metadataBase` for link previews |

Secrets live only in environment variables, never in code, fixtures or prompts.

---

## 10. Running, testing and CI

**Everything at once:** `.\med.cmd` on Windows, or `python med.cmd` elsewhere. It:
1. frees ports 3000, 8000 and 8545;
2. writes a local-only `backend/.env` if there is none;
3. installs what is missing;
4. starts a Hardhat node, if Node is 22.13 or later (else it uses `memory`), then deploys the registry and writes the chain settings into `.env`, keeping other lines and leaving your own `CHAIN_RPC_URL` or relayer key alone;
5. migrates the database, starts the API and seeds the synthetic demo;
6. starts the frontend and streams every log.

**Separately:**
- Backend: `cd backend; uv sync; uv run alembic upgrade head; uv run uvicorn app.main:app --port 8000`, then `uv run python scripts/seed_demo.py`.
- Frontend: `cd frontend; npm install; npm run dev`.

**Demo data** (`scripts/seed_demo.py`, all synthetic):
- patient *Asha Sharma (demo)* and doctor *Dr. Meera Rao (demo)*, with fixed ids;
- four reports: three sealed, and one left with a misread value for the review step;
- 30 days of access for the doctor.

Running it again changes nothing; delete `medichain-dev.db` and `backend/storage/` to start over.

| Suite | Command | Count (28 Nov 2026) |
|:---|:---|:---|
| Contracts | `cd contracts; npm ci; npm test` (Hardhat tests, then `tsc`) | 18 |
| Backend | `cd backend; uv run pytest` | 136. The 3 in `tests/test_hardhat.py` need `npm run node` and are skipped otherwise; with `REQUIRE_HARDHAT=1` (set in CI) a missing node fails, and the restart test **resets the node** |
| Frontend | `cd frontend; npm test`, `npx tsc --noEmit`, `npx next build` | 76 |

**Other contract commands:** `npm run export-artifact` after editing the contract (a test fails if `DocumentRegistry.json` is stale), `npm run gas` and `npm run node`.

**CI** (`.github/workflows/ci.yml`) runs the contract suite, then the backend suite against a Hardhat node, on pushes to `master` and on pull requests. No successful run has been confirmed yet. The frontend is not in CI.

---

## 11. Gotchas

| Area | Gotcha |
|:---|:---|
| Files | Line endings are CRLF (`core.autocrlf=true`); scripted replacements must normalise `\r\n`. `.sol` files are pinned to LF, because the bytecode embeds a hash of the source. Long bash heredocs break the agent shell tool; write files with the Write tool |
| Commands | Run `npm` from `frontend/` or `contracts/`, never the root, which has no `package.json` |
| Commits | Gate them on the `uv run pytest` exit code, never on piped output |
| Frontend packages | npm only; `package-lock.json` is the one lockfile, and CI installs from it with `npm ci`. To add a dependency: `npm install <pkg>` |
| Frontend tests | Vitest 5 uses oxc (`vitest.config.mts`); there is no jest-dom, so assert on `.textContent`. jsdom's `<dialog>` is stubbed in `src/test/setup.ts`, so Escape stacking can only be checked in a real browser |
| Browser pane | When the in-app browser pane is hidden, `requestAnimationFrame` doesn't run and Motion animations freeze |
| Styling | `text-xs` is 13 px; `hover:` applies only on devices that can hover. Toasts sit under modal dialogs, so messages for actions inside a dialog render in the dialog |
| Chart | The chart line draws with a clip-path wipe; `stroke-dashoffset` breaks on its non-scaling stroke |
| Backend | SQLite returns naive timestamps; wrap them with `policy.aware()`. `safe-pysha3` is overridden away in `pyproject.toml` (it needs a C compiler) |
| `med` | It runs the repo's own `next` binary by path. If you restart the Hardhat node while the API runs, restart the API too. With more than about 40 sealed reports `[ESTIMATE]`, the startup replay may exceed `med`'s 120 s wait |
| Next.js 16 | When upgrading: add image `quality` 70 and 72 to `images.qualities`, and remove the `postcss` override in `frontend/package.json` |
| Dependencies | `npm audit` in `contracts/` reports a `zod` advisory under Hardhat, in dev tools only, with no fix available |
