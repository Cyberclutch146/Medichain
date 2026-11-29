# MediChain API (backend)

FastAPI + SQLAlchemy 2 (async) + Alembic. Reference: [docs/TECHNICAL.md](../docs/TECHNICAL.md). Rules: [AGENTS.md](../AGENTS.md).

## Run

```bash
cd backend
uv sync                      # Python 3.12+; creates .venv
cp .env.example .env         # then set SUPABASE_JWT_SECRET or SUPABASE_URL
uv run alembic upgrade head  # create / migrate the database
uv run uvicorn app.main:app --reload --port 8000
```

Interactive API docs: http://localhost:8000/docs. Every route lives under `/api/v1`.

## Local demo (no Supabase, no testnet)

In `.env`, set any local string as `SUPABASE_JWT_SECRET`, a generated `MASTER_KEK`, and:

```bash
DEV_LOGIN=true        # POST /api/v1/dev/token {"as": "patient"|"doctor"} returns a demo token
CHAIN_RPC_URL=memory  # the registry runs on an in-process EVM instead of Polygon Amoy
```

`med`, from the repository root, does all of this and runs a real local chain instead: it starts a Hardhat node on port 8545 (a block every 2 s), deploys the registry and writes `CHAIN_RPC_URL`, `CHAIN_ID=31337`, `REGISTRY_ADDRESS` and Hardhat's public relayer key into `backend/.env`, keeping every other line. It leaves your own `CHAIN_RPC_URL` or relayer key alone. It uses `memory` when Node is older than Hardhat needs (22.13), or when you set `CHAIN_RPC_URL=memory` in the shell. To run the node by hand: `npm run node` in `contracts/`, then `uv run python scripts/deploy_contract.py --local`.

Then, with the API running, seed it once:

```bash
uv run python scripts/seed_demo.py
```

The seed creates Asha Sharma (patient) and Dr. Meera Rao (doctor), both synthetic, and four lab reports for Asha. Three are confirmed and registered on chain; one is left with a misread value for the review step. Dr. Rao gets 30 days' access to every report. Everything goes through the API, so extraction, consent and chain registration run for real. Running the seed again changes nothing; to start over, delete `medichain-dev.db` and `storage/`, then run `alembic upgrade head`.

- **Guarded:** the API refuses to start with `DEV_LOGIN`, `CHAIN_RPC_URL=memory` or a Hardhat chain (`CHAIN_ID=31337`) against anything but SQLite, so a deployed database can't mint its own tokens or point at a throwaway chain. It also refuses a Hardhat default key on any other chain id. `/dev/token` doesn't exist unless `DEV_LOGIN=true`.
- **Local chains forget everything when they stop** (in-memory or Hardhat). At startup the API redeploys the registry if it's gone and registers the locally registered reports again, one transaction each, so verification still matches the database; records from other networks are never rewritten. Transaction hashes change. If you restart the Hardhat node while the API runs, restart the API too.

Phone sign-in through Twilio also needs `PHONE_OTP_SECRET`, a random value of its own (never `MASTER_KEK`): `python -c "import secrets;print(secrets.token_hex(32))"`. Changing it signs phone users out.

## Test

```bash
uv run pytest
```

Tests use an in-memory SQLite database and self-signed test tokens; no Supabase project is needed.

`tests/test_hardhat.py` runs against a real Hardhat node and is skipped when none is running. `REQUIRE_HARDHAT=1` (set in CI) makes a missing node a failure and adds the restart test, which **resets the node** (restart a running demo API afterwards). CI (`.github/workflows/ci.yml`) runs the contract and backend tests; not the frontend's.

## Routes so far

| Method | Path | Who | What |
|:---|:---|:---|:---|
| `POST` | `/auth/session/exchange` | any signed-in user | Verifies the Supabase token, creates or updates the user, returns profile and role |
| `GET` / `PATCH` | `/me` | any signed-in user | Read or edit `full_name` and `phone` (role and id are never editable) |
| `POST` | `/documents` | patient | Multipart upload (PDF, PNG, JPEG by content, ≤ 15 MB); optional `X-Content-SHA256` check; encrypted before storage |
| `GET` | `/documents` | patient | Own documents, newest first |
| `GET` | `/documents/{id}` | owner, doctor with active consent | Metadata |
| `GET` | `/documents/{id}/file` | owner, doctor with active consent | The exact original bytes, decrypted on the way out, `Cache-Control: no-store` |

| `POST` | `/consents` | patient | Grant a doctor access until `expires_at` (≤ 90 days): every report, or only `document_ids` |
| `DELETE` | `/consents/{id}` | patient | Revoke at once (idempotent) |
| `GET` | `/consents` | patient, doctor | Grants made (patient) or received (doctor), with `status`: active, expired, revoked |
| `GET` | `/access-log` | patient | Every access to their records, newest first, with `chain_intact` |
| `GET` | `/doctor/patients` | doctor | Patients with an active grant |
| `GET` | `/doctor/patients/{id}/documents` | doctor | The reports that patient shared |

| `GET` | `/documents/{id}/extraction` | owner, doctor with active consent | Values read from the report, each with page, box, lab flag, review state and correction history (logged) |
| `PATCH` | `/observations/{id}` | owner (patient) | Correct or accept a value; the previous value is kept as a revision; must use the test's unit and be plausible |
| `GET` | `/analytics/series?analyte=&from=&to=&patient_id=` | owner, doctor with active consent (`patient_id` required) | One test's confirmed values in date order, each with range, flag and source; a doctor sees only shared reports (logged) |
| `GET` | `/analytics/compare?a=&b=` | owner, doctor with consent for both | Tests both reports share, with `delta` (b − a) and direction; tests in only one report listed apart (logged per report) |
| `GET` | `/analytics/significance?analyte=&a=&b=&patient_id=` | owner, doctor with active consent | Whether the change between two results (default: the last two) exceeds normal variation (Reference Change Value, AI Plan 02 LB-1): `pct_change`, the RCV band and its inputs, a verdict, and fixed wording (patient or clinician). Logged |
| `POST` | `/assistant/query` | patient | Rules-only assistant: red flags and refusals first, then latest value, change and "what changed since <month>" answered from confirmed values, each sentence citing its observations. The question is never stored or logged |
| `GET` | `/doctor/patients/{id}/summary` | doctor with active consent | One page: each test's latest confirmed value, the one before and the change, each citing report and page; lab-flagged tests first; access expiry (logged). JSON only, no PDF yet |
| `POST` | `/documents/{id}/confirm` | owner (patient) | Refused (`409`) while any value needs checking; confirms the values (AI rule R3), then writes `keccak256(sha256 ‖ salt)` on chain once; an outage leaves `registration_pending`, and confirming again retries |
| `GET` | `/documents/{id}/verification` | owner, doctor with active consent | Salt, commitment, transaction, and a live read of the contract (logged) |

**Encryption:** each file gets its own AES-256-GCM key, wrapped with `MASTER_KEK`; the commitment salt is wrapped the same way. Storage only ever sees ciphertext (Supabase Storage when `SUPABASE_SERVICE_KEY` is set, else the local `storage/` folder).

**Access control and audit:** every document read goes through `app/core/policy.py` and writes an `access_events` row in the same transaction, before any data leaves. Events are hash-chained per patient (`event_hash = sha256(prev_hash ‖ canonical(event))`; Postgres serialises appends with an advisory lock). A missing document and someone else's document get the same `404`, so existence is never revealed. Doctors read only what an active, unrevoked, unexpired consent covers; admins have no document access.

Roles (`patient`, `doctor`, `lab`, `admin`) come only from the token's `app_metadata.role`, which Supabase lets the server set and the user cannot. Anything else maps to `patient`.

## Extraction

- **What is read:** PDFs with a text layer, by rules in `app/modules/extraction.py` (no model). The catalogue covers HbA1c, fasting and post-prandial glucose, creatinine, eGFR, total, HDL and LDL cholesterol, and triglycerides. Each value keeps its unit, the lab's printed range and a flag against that range (`low`, `normal`, `high`; none when no range is printed).
- **Held for review:** a value in an unexpected unit, or outside wide sanity limits (a likely misread), gets `needs_review` with a reason. Each value also carries `expected_unit`, the unit a correction must use. The report can't be confirmed until each one is corrected or accepted.
- **Not read yet:** scans and photos (`extraction_status: manual`). OCR and a model fallback need the model gateway and `model_runs` (AI Plan 06).
- **Only confirmed values** (`status: confirmed`) reach analytics. Series and compare do plain arithmetic on stored values (AI rule R1); they never say whether a change is better or worse.
- **Assistant:** no LLM yet. Keyword rules route a question to one of a few answers built by code (AI rules R1, R2); red-flag phrases (English, Hindi, Hinglish) return an urgency card, and dosing, medicine changes, diagnosis and other people's records are refused with fixed wording. Anything else gets example questions. The LLM planner of AI Plan 04 needs the model gateway, `model_runs` and a gold set first (R5, R8); this rules path stays as its fallback (R10).
- **Significance:** the variation figures in the catalogue are demo values (`cv_i_source` says so) until checked against the EFLM database. The lab of each result isn't stored yet, so `comparability.same_lab` is `null` (unknown), not a promise the results are comparable.

## Chain (web3)

- **Contract:** [`contracts/src/DocumentRegistry.sol`](../contracts/src/DocumentRegistry.sol) (v2), exported to `contracts/DocumentRegistry.json` (ABI + bytecode), which the API loads at runtime. Only allowed registrars (the API's relayer) can register or anchor a batch Merkle root; zero and duplicate commitments and roots revert; the owner only sets registrars. No PHI, identities or consent on chain. The API doesn't call `anchorRoot` yet: it still registers one commitment per report ([ROADMAP §5.2](../docs/ROADMAP.md#52-blockchain-plan-phases-36), phase 5).
- **RPC budget** (`app/core/chain.py` owns every call; [TECHNICAL §7.4](../docs/TECHNICAL.md#74-chain-client-backendappcorechainpy)): web3's call-adding middleware and silent HTTP retries are off; each request is counted, limited to `RPC_MAX_PER_MINUTE` and backed off on 429 / `-32005`. The chain id and the registry's code are checked once (a mismatch or a missing contract stops startup; an unreachable RPC doesn't, and the checks run again before the first use). The nonce is tracked in memory, fees are reused for 60 s and capped by `MAX_FEE_GWEI`, gas is fixed (`ANCHOR_GAS_LIMIT`), receipts are polled every `CHAIN_BLOCK_TIME_S`, and block times come from the event. When the budget is used up, the live read in `GET /verification` is skipped (`on_chain: null`) rather than queued.
- **Measured on a Hardhat node (28 Nov 2026):** an anchor with warm caches makes 2 calls (send, receipt), plus 1 `eth_feeHistory` when the fees are over 60 s old; the first in a process also reads the chain id, the code and the nonce (6 in all).
- **Tests:** the contract's own are in `contracts/test/` (`cd contracts && npm ci && npm test`). The backend runs the exported artifact on an in-process EVM (`eth-tester` + `py-evm`), so no node or testnet is needed: `tests/test_contract.py`, `tests/test_chain.py`, `tests/test_chain_client.py` (call budgets, against a scripted node).
- **After editing the contract:** in `contracts/`, `npm run export-artifact` (a contract test fails if the JSON is stale). `npm run gas` prints the gas report; `npm run node` starts a local chain (id 31337, a block every 2 s).
- **Deploy to Polygon Amoy** (not yet tried): make two testnet-only keys and fund both from a faucet. Then `CHAIN_RPC_URL=… OWNER_PRIVATE_KEY=… RELAYER_ADDRESS=… uv run python scripts/deploy_contract.py` and put the printed `CHAIN_ID` and `REGISTRY_ADDRESS` in `.env`, with the relayer's key as `RELAYER_PRIVATE_KEY`. The owner key stays off the API's server. The 30 gwei minimum tip for Amoy in `chain.py` is [VERIFY].
- **Checking a file** (what the browser verifier will do): download the file and `GET /verification`, compute `keccak256(sha256(file) ‖ salt)`, and call `verify(commitment)` on the contract directly, without trusting this API.

## Changing the schema

Edit `app/db/models.py`, then:

```bash
uv run alembic revision --autogenerate -m "<what changed>"
```

`tests/test_migrations.py` fails if a model changes without a migration.
