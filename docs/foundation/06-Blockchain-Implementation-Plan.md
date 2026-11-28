# 06 — Blockchain Implementation Plan

> **Status:** Phases 1 and 2 (§7) built, 28 Nov 2026: `anchorRoot` costs 48,295 gas (`ANCHOR_GAS_LIMIT` 63,000). Measured on a Hardhat node: a warm anchor makes 2 RPC calls (send, receipt), plus 1 `eth_feeHistory` when fees are over 60 s old, which §4.2's list leaves out; the first in a process makes 6 (also chain id, code, fees, nonce). The rest is a proposal, not built; §2 describes the code before Phase 1.
> **Scope:** the blockchain layer only: the contract, a local Hardhat chain, an RPC-frugal chain client, batched Merkle anchoring with a background worker, plus the session caching and backend changes the chain work depends on.
> **Out of scope for now:** audit-log anchoring, the public `/verify` page, EIP-712 lab signatures, IPFS/Pinata, consent receipts. They build on this and come later (§9).
> **Builds on:** the work recorded in [`handoff.md`](../../handoff.md) (frontend remediation, backend slices 1–13), all merged into `master`; see §2.1. The receipt check follows "The Seal" in [Design Plan 03 §4](../design/03-Motion-and-Animated-Components-Plan.md#4-the-focal-moment--the-seal), which [Design Plan 06 §6](../design/06-Motion-Audit-and-Component-Build-Plan.md#6-deferred-needs-real-events) deferred until a real hash and registry read existed.

---

## 1. Decisions this plan is built on

| # | Decision | Why |
|:--|:--|:--|
| D1 | **Local chain = Hardhat node** (`npx hardhat node`, chain id 31337) for development and integration tests. Polygon Amoy stays the shared testnet. | A real JSON-RPC node behaves like Amoy (mining, receipts, nonces) where the in-process EVM does not. |
| D2 | **Hardhat compiles and tests the contract**; the backend keeps reading one exported file, `contracts/DocumentRegistry.json`. | The backend needs no Node toolchain at runtime, and `py-solc-x` goes away. |
| D3 | **Deploy with the existing Python script** (`backend/scripts/deploy_contract.py`) against any RPC, Hardhat included. No Hardhat Ignition. | One deploy path for local, CI and Amoy. |
| D4 | **The RPC is a budget, not a free resource.** One client module owns every RPC call, counts them, rate-limits them and caches what never changes (§4). | Public Amoy endpoints rate-limit; a dashboard must never depend on them. |
| D5 | **No live chain reads while pages load, and none from the server for users.** Routine screens read Postgres. A live read happens only when someone presses "Check this report", and **the browser makes it** (the Seal, Design Plan 03 §4: hash the file locally, read the public registry with viem). The server reads the chain only in the worker's reconciliation. | Removes the N-calls-per-load storm (audit in §2). A check done in the browser doesn't have to trust our server, and it never uses the server's RPC allowance. |
| D6 | **Writes are batched and asynchronous.** Confirming a report queues a leaf; a worker anchors one Merkle root per batch through `anchorRoot`. | One transaction per batch instead of one per report, and no HTTP request waits for mining. |
| D7 | **The queue is a Postgres table** (transactional outbox). No Redis. | Nothing new to run; a crash cannot lose a confirmed report. |
| D8 | **Sessions are cached**: verified tokens map to the user for up to 60 s on the server; the browser keeps its token across reloads (§6). | Every request currently re-reads the user row, and every page reload signs in again. |
| D9 | `CHAIN_RPC_URL=memory` (eth-tester) **stays for the fast unit tests** only. | Unit tests run in seconds with no node. |

---

## 2. What the code does today (verified 28 Nov 2026)

| Finding | Where |
|:--|:--|
| The dashboard fetches `/verification` for every sealed report, and each one makes a live `verify()` RPC call and writes an audit row. | `frontend/src/lib/api.ts` `loadRecord`; `backend/app/modules/chain.py` `read_verification` (`read_chain=True`) |
| **The frontend never reads that RPC result**: `ApiVerification` has no `on_chain` field. | `frontend/src/lib/api.ts` |
| It runs again on 7 triggers: mount, upload, correct, confirm, revoke, grant, share. | `frontend/src/app/dashboard/page.tsx` `refresh()` |
| Loading the record takes 2 HTTP calls per report (`/extraction` + `/verification`) plus 5 more. | `loadRecord` |
| Confirm registers on chain inside the HTTP request, under a process-wide lock, waiting for the receipt (timeout 120 s). Each transaction costs about 12–30 RPC calls [ESTIMATE: web3.py v7 polls the receipt every 0.1 s by default]. | `chain.py` `confirm_document`, `core/chain.py` `Chain.send` |
| A failed registration stays `registration_pending` until the patient presses Confirm again. | `confirm_document` |
| `anchorRoot()` exists and is never called. It is **owner-only**, and **anchoring the same root twice overwrites its timestamp**. | `contracts/DocumentRegistry.sol` |
| The relayer key is also the contract owner, so the hot key can add registrars. | `core/chain.py` `deploy()` |
| Every authenticated request runs `SELECT users` in `sync_user`; the browser keeps its token in a module variable, so every reload calls `/dev/token` again. | `core/security.py`, `api.ts` |
| The doctor workspace makes no RPC calls. | `loadPatientFile` |

### 2.1 Already built, so this plan reuses it (from `handoff.md`)

Every branch in `handoff.md` (`claude/ecstatic-lamport-fje8le`, `claude/backend`, `claude/privacy-helix`, `claude/upgrade-next-15-5`) is merged into `master`; checked with `git fetch` on 28 Nov 2026, no unmerged commits. The audit in §2 read the merged code.

| Already there | How this plan uses it |
|:--|:--|
| Backend slice 4: registrar-only `register`, `roots` mapping, confirm → `registration_pending` on outage, eth-tester tests | Phase 1 extends this contract (v2), and Phase 5 replaces the synchronous register. The existing tests stay as the legacy check. |
| `dev.py`: demo sign-in and memory chain, refused unless SQLite | The Hardhat chain gets the same guard: chain id 31337 only with SQLite and a Hardhat key only on 31337. |
| `lib/sha256.ts` with the hand-written fallback (decision D-B: `crypto.subtle` is missing on plain-HTTP LAN URLs) | The Seal hashes with `sha256Hex`, never `crypto.subtle` directly. |
| `SealState` (landing), the receipt drawer with a seal that draws on open, the masthead slip's seal | Moved to `components/seal/` (the prep step Design Plan 06 §6 names). The seal draws only for a real anchored state; queued or submitted shows the dashed "Being sealed" ring (Plan 03 §4.1 phase 3c). |
| Native `<dialog>` drawer; toasts sit under the top layer | The Seal's result is announced **inside** the drawer (`aria-live="polite"`), never as a toast. |
| No fake progress timers; no "Verified" without an issuer signature | The progress ring follows bytes actually hashed. The wording says "Matches the copy sealed on ‹date›"; "Verified" and any lab name wait for EIP-712 signatures (§9). |
| "Not built yet" list: workers, registration retry, rate limiting | Phases 2 and 5 build exactly these for the chain. Idempotency-Key is not needed for confirm: the document's status already makes it idempotent. |
| Two frontend lockfiles (`pnpm-lock.yaml` tracked, `package-lock.json` local) | Adding `viem`: `pnpm add --lockfile-only viem`, then `npm install`, from `frontend/`. `contracts/` gets its own `package.json`, as `handoff.md` §4 expected. |
| Working habits: CRLF files, commit only after `uv run pytest` passes (not piped), write files with the Write tool, hidden browser pane freezes `requestAnimationFrame` | Apply to every phase; check the Seal's motion with the pane visible. |

---

## 3. Contract: DocumentRegistry v2

A new deployment, not an upgrade (the contract has no proxy and gets none). v2's ABI is a **superset** of v1's, so the same ABI can still call `verify()` on an old v1 address for reports registered one by one.

### 3.1 Interface

| Member | Change from v1 | Notes |
|:--|:--|:--|
| `owner` (immutable) | same | A **cold** key. Only the deploy script holds it; the backend never does. |
| `registrars(address) → bool`, `setRegistrar(address, bool)` onlyOwner | same | The relayer is a registrar, not the owner. Removing the relayer is the emergency stop, so no separate pause switch. |
| `register(bytes32)` onlyRegistrar | same | Kept for the superset ABI and a future single lab registration. The backend stops calling it. |
| `verify(bytes32) → (bool, address, uint64)` | same | Legacy check for v1 registrations. |
| `anchorRoot(bytes32 root)` | **onlyRegistrar** (was onlyOwner); reverts `ZeroRoot`, **`AlreadyAnchored`** | A root is written once, and its first timestamp is final. |
| `roots(bytes32) → uint64` | same getter | `> 0` means anchored, at that block time. |
| `event RootAnchored(bytes32 indexed root, address indexed registrar, uint64 timestamp)` | **adds `registrar`** | The timestamp comes from the receipt's log, so no `getBlock` call. |
| `verifyInclusion(bytes32 leaf, bytes32[] proof, bytes32 root) pure → bool` | **new** | The reference Merkle check (§5). Lets anyone verify from a block explorer, and lets tests cross-check the Python and TypeScript implementations. No state, no gas when called. |

Nothing personal goes on chain: only roots, commitments and registrar addresses (AGENTS.md §3.5). Batch sizes and leaf counts are not emitted, so the chain does not reveal how many reports or patients a batch held.

### 3.2 Hardhat project (`contracts/`)

| File | Purpose |
|:--|:--|
| `contracts/package.json`, `hardhat.config.ts` | Hardhat with the Solidity 0.8.24 compiler, optimizer 200 runs (same as today). Hardhat 3 if it is the stable release when installed, else Hardhat 2.22+ [VERIFY]; nothing below depends on which. |
| `contracts/src/DocumentRegistry.sol` | Moved from `contracts/DocumentRegistry.sol` (`paths.sources = "src"`). |
| `contracts/test/DocumentRegistry.test.ts` | Contract tests (§8.1). |
| `contracts/scripts/export-artifact.ts` | Writes ABI + bytecode to `contracts/DocumentRegistry.json`, the file the backend loads. |
| Node config | `mining: { auto: false, interval: 2000 }` in a `localPolygon` profile, so blocks arrive every 2 s as on Amoy and the UI really shows "submitted" before "sealed". Automine stays the default for tests. |

Accounts on the local node: **#0 = owner** (deploys and calls `setRegistrar`), **#1 = relayer** (the backend's `RELAYER_PRIVATE_KEY`). These keys are public test keys printed by Hardhat. The backend refuses to start if a Hardhat default key is configured with any chain id other than 31337.

### 3.3 Running it locally

- `med.cmd` gains one step: if Node is available, it starts `npx hardhat node` on port 8545, runs the deploy script (owner #0, relayer #1), and writes `CHAIN_RPC_URL`, `CHAIN_ID=31337`, `REGISTRY_ADDRESS` into the local-only `backend/.env`. Without Node it falls back to `CHAIN_RPC_URL=memory`, as today.
- `.claude/launch.json` gains a `chain` entry for the Hardhat node.
- A Hardhat node forgets everything when it stops. On API startup, if the network is local (31337 or memory) and `eth_getCode(REGISTRY_ADDRESS)` is empty, the backend redeploys (same address: deployer #0 at nonce 0) and re-anchors every root the database says is anchored. This replaces today's `replay_memory_chain`, which re-registers documents one by one.

---

## 4. RPC budget: the chain client

One module, `backend/app/core/chain.py`, owns every RPC call. Nothing else imports web3.

### 4.1 What is cached, and for how long

| Value | Today | Plan |
|:--|:--|:--|
| Chain id | `eth_chainId` on every transaction | Read **once at startup**, checked against `CHAIN_ID`; a mismatch refuses to start. |
| Contract exists | never checked | `eth_getCode` **once at startup**. |
| Nonce | `eth_getTransactionCount` on every transaction | Read **once** when the worker becomes leader, then tracked in memory and stored with each signed transaction. Re-read only after a "nonce too low" error. |
| Gas limit | `eth_estimateGas` on every transaction | Fixed `ANCHOR_GAS_LIMIT` (the Hardhat gas report for `anchorRoot` × 1.3). Estimate once only if a transaction runs out of gas. |
| Fees | 2 calls per transaction | One `eth_feeHistory` call per batch, reused for 60 s; capped by `MAX_FEE_GWEI`. Amoy enforces a minimum priority fee [VERIFY value]. |
| Block time of an anchor | `eth_getBlockByNumber` | Read from the `RootAnchored` log in the receipt. |
| Confirmation depth | n/a | One `eth_blockNumber` per worker tick, **shared by every submitted batch**. |
| A root that has been anchored and has enough confirmations | n/a | **Stored in Postgres for good.** A final root never changes, so this needs no expiry. |
| "Check this report" result | n/a | Kept in the browser per report for 10 minutes; a second press shows the earlier result and when it was checked. |

### 4.2 Calls per operation (targets, to be measured in Phase 2)

| Operation | Today [ESTIMATE] | Plan [TARGET] |
|:--|:--|:--|
| Dashboard load, 25 sealed reports | 25 | **0** |
| Each of the 7 refresh triggers | 25 | **0** |
| Confirm 1 report (the HTTP request) | 12–30 | **0** |
| Anchor a batch of any size | n/a | **2–4**: send, 1–3 receipt polls at block time; the shared block-number read on top |
| "Check this report" | n/a | **Server: 0.** Browser: 1 read of the public endpoint, 0 if checked in the last 10 min |
| Worker idle tick | n/a | **0**: it only reads the chain when it has a submitted batch |
| Startup | 0 | 3, once |

### 4.3 Guard rails

- **Token bucket**: at most `RPC_MAX_PER_MINUTE` calls (default 60) per process. The worker waits for a token instead of exceeding it.
- **Browser reads** use `NEXT_PUBLIC_CHAIN_RPC_URL`, a public endpoint with no key (the local node, or a public Amoy URL). A failure says so ("Couldn't reach the public record") and offers a retry. It is never shown as a mismatch.
- **Rate-limit errors** (HTTP 429, JSON-RPC `-32005`) trigger exponential backoff with jitter. They are never retried in a tight loop.
- **Polling interval** = the chain's block time (`CHAIN_BLOCK_TIME_S`: 2 for Amoy and the local profile), never web3's 0.1 s default.
- **Counting**: every call goes through one wrapper that counts calls by method. The worker logs the counts per tick (method names and numbers only, no identifiers). Tests use the same counter to assert budgets (§8.3).
- **One HTTP connection** per process (keep-alive), with a 10 s timeout.
- **JSON-RPC batching** (several calls in one HTTP request) is not used: many providers still count each call inside a batch against the limit [VERIFY], and the budget above is already small.
- **No Multicall3, no indexer** (The Graph, Ponder, Goldsky): after these changes there are too few reads to need them.

---

## 5. Merkle batching

### 5.1 Encoding (v1, frozen once Phase 4 ships)

- **Hash:** keccak256.
- **Leaf:** `keccak256(0x00 ‖ kind ‖ payload)`. `kind` is one byte: `0x01` document. `0x02` (audit-log head), `0x03` (consent receipt) and `0x04` (issuer status) are reserved for later phases. For a document, `payload` = the existing 32-byte commitment `keccak256(sha256(file) ‖ salt)`. The commitment scheme does not change.
- **Node:** `keccak256(0x01 ‖ min(a, b) ‖ max(a, b))`. Sorting each pair means a proof is just the list of sibling hashes, with no left/right flags. The `0x00`/`0x01` prefixes stop a node being passed off as a leaf.
- **Leaf order:** deduplicated, then sorted ascending by byte value, so the root does not depend on insertion order.
- **Odd level:** the unpaired last node moves up unchanged. It is never duplicated, which avoids the duplicated-node ambiguity (CVE-2012-2459).
- **Single leaf:** the root is the leaf itself, and the proof is empty.
- **Proof check:** start with the leaf; for each sibling, `node(current, sibling)`; compare with the root. The same algorithm runs in Python (`app/core/merkle.py`), Solidity (`verifyInclusion`) and, later, TypeScript, all checked against one shared vector file, `contracts/test/merkle-vectors.json`.

### 5.2 Tables (migration 0007)

**`anchor_batches`**

| Column | Notes |
|:--|:--|
| `id`, `seq` (unique, increasing) | |
| `root` (32 bytes, unique) | Fixed once the batch is built: retries never change it. |
| `leaf_count` | Kept off chain only. |
| `status` | `built → signed → submitted → anchored`. After `ANCHOR_MAX_ATTEMPTS` failures it stays retryable but is shown as delayed. |
| `network`, `chain_id`, `contract` | |
| `nonce`, `tx_hash`, `raw_tx` | Written **before** broadcast. |
| `block`, `block_time` | From the receipt log. |
| `attempts`, `next_attempt_at`, `last_error` | `last_error` holds an error code only: never PHI or raw RPC payloads. |
| `checked_at`, `created_at`, `submitted_at`, `anchored_at` | |

**`anchor_leaves`**

| Column | Notes |
|:--|:--|
| `id`, `kind`, `document_id` (nullable for later kinds) | |
| `leaf` (32 bytes, **unique**) | Stops the same commitment being queued or anchored twice. |
| `batch_id` | `NULL` while queued. A partial index on `batch_id IS NULL` makes the queue scan cheap. |
| `proof` | JSON list of hex siblings: about 10 × 32 bytes for a batch of 1,024. |
| `created_at` | |

**Documents:** `status` becomes `uploaded → confirmed → registered`, where `registered` now means anchored with enough confirmations. Existing `registration_pending` rows become `confirmed`, with a queued leaf, in the same migration. Rows already in `chain_registrations` stay as they are and keep verifying through `verify()` at their own contract address.

**API:** `DocumentOut` gains `anchor_status`: `queued | submitted | anchored | delayed | legacy | null`, computed by a join in the same query.

### 5.3 Batch rules

- Build a batch when queued leaves reach `BATCH_MAX` (default 256) **or** the oldest queued leaf is older than `BATCH_MAX_WAIT_S` (default 600 s on Amoy, 2 s on the local chain).
- Building, assigning leaves and storing proofs happen in one database transaction. If it fails, the leaves stay queued.

---

## 6. Sessions and backend changes

### 6.1 Server-side session cache

- A process-local cache: key = SHA-256 of the bearer token; value = the user's id, role, email and name; the entry expires at the **earlier of** the token's `exp` and 60 s; at most 10,000 entries (LRU).
- A hit skips the JWT decode and the `SELECT users`. A miss runs today's `verify_token` + `sync_user` unchanged.
- The role still comes only from the token's `app_metadata`. The cache never makes a role last longer than the token does.
- `PATCH /me` evicts that user's entries. Routes that change the user re-load it from their own database session instead of using the cached snapshot.
- What this does not change: a signed-out token stays valid until it expires, as it does today (JWTs are stateless). The 60 s limit keeps any staleness short.
- JWKS keys are already cached by `PyJWKClient`.

### 6.2 Browser session

- The demo token is kept in `sessionStorage` with its expiry and reused until 60 s before it expires, instead of a new `/dev/token` call on every reload. The existing retry-once-on-401 stays.
- When real Supabase sign-in arrives (plan 05, slice A2), `supabase-js` owns this and the shortcut goes.

### 6.3 One request for the patient's record

- New `GET /record`: documents + their extracted values + `anchor_status` in **3 queries** (documents; observations `IN (…)`; leaves joined to batches), replacing 1 + 2N HTTP calls.
- Audit stays per document: it writes one `list` event plus one `view_extraction` event per report, all in **one transaction with one lock**. Every read still goes through `policy` and writes an `access_events` row (AGENTS.md §3.1).
- `loadRecord` drops from 2N + 5 requests to 5. The receipt (salt, commitment, proof) is fetched only when the receipt drawer opens.

### 6.4 Database settings

- Postgres engine: `pool_pre_ping=True`, an explicit pool size, and `statement_cache_size=0` when going through Supabase's transaction pooler [VERIFY against Supabase's current pooler docs].
- A composite index `access_events (patient_id, id)` for the "latest hash" lookup every audit append does.

---

## 7. Implementation phases

Each phase is one vertical slice and one commit, with tests first (AGENTS.md §2). Phase 3 does not depend on the contract and can go first if the RPC load is urgent.

### Phase 1 — Hardhat project and contract v2

- **Create:** the `contracts/` Hardhat project (§3.2), `contracts/test/DocumentRegistry.test.ts`, `contracts/test/merkle-vectors.json`, `contracts/scripts/export-artifact.ts`.
- **Modify:** `DocumentRegistry.sol` → v2 (moved to `contracts/src/`), the exported `contracts/DocumentRegistry.json`.
- **Remove:** `backend/scripts/compile_contract.py`, `py-solc-x`, and the Python test that compiled the source. Hardhat's test checks the exported file instead.
- **Tests:** §8.1 and a gas report for `anchorRoot`.
- **Risks:** Hardhat 2 versus 3 differences in config and test style; the exported bytecode must match what the backend deploys.
- **Done when:** `npm test` in `contracts/` passes, the gas report gives a figure for `ANCHOR_GAS_LIMIT`, and the backend's eth-tester tests still pass with the new artifact.

### Phase 2 — Chain client and the local node

- **Modify:** `core/chain.py` (startup checks, cached chain id, nonce tracking, fixed gas limit, fee cache, polling at block time, token bucket, call counter, log-based block time), `core/config.py` (`CHAIN_ID`, `CHAIN_BLOCK_TIME_S`, `RPC_MAX_PER_MINUTE`, `ANCHOR_GAS_LIMIT`, `MAX_FEE_GWEI`, `CHAIN_CONFIRMATIONS`), `scripts/deploy_contract.py` (separate owner and relayer keys), `dev.py` (redeploy-and-replay for local chains), `med.cmd`, `.claude/launch.json`, `.env.example`.
- **Tests:** startup refuses a chain id mismatch and a Hardhat key off 31337; the counter shows each operation's calls; a 429 makes the client back off. Integration tests marked `hardhat` run against a real node, are skipped when none is running, and run in CI.
- **Risks:** Windows process handling in `med.cmd` (it already handles two child processes); port 8545 already in use.
- **Done when:** `med` starts a Hardhat chain, and a single anchor makes the number of calls in §4.2, measured.

### Phase 3 — No chain reads on page loads; the Seal; sessions; one record request

- **Backend modify:** `modules/chain.py` (`GET /verification` reads only the database and logs `view_receipt` instead of `verify`), `core/security.py` (cache), `modules/auth.py` (evict on `PATCH /me`), new `GET /record`, `db/session.py`.
- **Frontend modify:**
  - `api.ts`: `loadRecord` uses `/record`; the token is kept in `sessionStorage`; the `OWN_READS` and `ACTIONS` maps learn `view_receipt`.
  - `ReceiptDrawer.tsx`: fetches the receipt when it opens.
  - `ReportDetailModal.tsx`: the badge reads the status, not a pre-fetched receipt.
- **Frontend create:** `components/seal/` (moved `SealState` plus `VerificationSequence`, Design Plan 03 §4) and `lib/verify.ts`. "Check this report" does four things:
  1. downloads the original (the existing audited `/file` read);
  2. hashes it with `sha256Hex`, the ring following real progress;
  3. recomputes the commitment with viem's `keccak256`;
  4. reads `verify(commitment)` from the registry with viem's `readContract`, at the contract address in the receipt.

  The states are Plan 03 §4.1's: match, mismatch, being sealed, and "couldn't reach the public record". Add `viem` with the two-lockfile steps in §2.1, plus `NEXT_PUBLIC_CHAIN_RPC_URL`.
- **Tests:**
  - Loading the record with 25 sealed reports makes **0** RPC calls and **5** HTTP requests.
  - `lib/verify.ts`: a correct file matches; a changed byte mismatches; an RPC error is reported as unreachable, not as a mismatch.
  - The browser's keccak commitment equals the backend's for the same file and salt.
  - The session cache never outlives `exp`, and `PATCH /me` is visible on the next request.
  - Consent-matrix tests for `/record`.
  - Update `test_who_may_confirm_and_verify` for the new action name.
  - Axe on the drawer.
  - Check the Seal's motion and reduced-motion path in a visible browser pane.
- **Risks:**
  - It changes the audit action name the access log shows.
  - The browser's RPC endpoint must allow cross-origin requests (Hardhat's node does; public Amoy endpoints [VERIFY]).
- **Done when:** the dashboard makes no RPC calls, the server makes no read calls for users, and a patient can check a report in the browser against the chain.

### Phase 4 — Merkle library

- **Create:** `app/core/merkle.py`, `tests/test_merkle.py`.
- **Tests:** every size from 1 to 33 leaves; every leaf's proof verifies; a changed leaf or sibling fails; a node passed off as a leaf fails; duplicates collapse; order does not change the root; **the Python result equals the contract's `verifyInclusion`** for every vector (on eth-tester).
- **Done when:** the vector file is frozen as v1.

### Phase 5 — Outbox, batches and the worker

- **Create:** migration `0007` (§5.2, with the data migration), `app/worker.py` (run with `python -m app.worker`; in the local demo it runs as a startup task of the API).
- **Modify:** `db/models.py`, `modules/chain.py` (confirm writes the leaf in the same transaction and returns `confirmed` with `anchor_status=queued`; **no chain call in the request**), `dev.py`, frontend (while any report is queued or submitted and the tab is visible, poll `GET /documents` at 3 s, doubling to at most 30 s, and stop when nothing is in flight. Each poll is one `list` audit row and no RPC. On the local chain a seal lands in one or two polls. Server-sent events, which Design Plan 06 §6 plans for upload stages, can replace this later).
- **Worker loop, each tick:**
  1. **Leader:** hold `pg_try_advisory_lock` on a fixed key (on SQLite: the single in-API task). Only the leader sends transactions, so nonces never collide.
  2. **Reconcile** batches in `signed` or `submitted`. A receipt present means it is mined. With no receipt, read `roots(root)`: if set, adopt it and read the block time from the `RootAnchored` log; if not, re-broadcast the stored `raw_tx` (same hash, so it cannot double-send).
  3. **Build** a batch if §5.3 says so.
  4. **Sign** with the tracked nonce, store `raw_tx`, `tx_hash` and `nonce` → `signed`. **Broadcast** → `submitted`.
  5. **Confirm:** once `blockNumber − block ≥ CHAIN_CONFIRMATIONS` (0 locally; Amoy [VERIFY Polygon finality]) → `anchored`, and its documents → `registered`. A receipt that disappears (reorg) moves the batch back to `signed`.
  6. **Failures:** backoff `min(15 s × 2^attempts, 30 min)` plus jitter. A revert from `AlreadyAnchored` means it already landed, so reconcile. Any other revert is a configuration problem: alert, stop sending, keep the leaves.
- **Tests:** 10 confirms produce 1 batch and 1 transaction; the confirm request makes 0 RPC calls; a crash injected at each state still ends with exactly one anchored root; the RPC down then recovering; a duplicate leaf is rejected; two workers, only one leads; a document is never `registered` before its batch is `anchored`; the migration drift test passes.
- **Risks:** this is the largest slice. If it is too big for one commit, split it into schema plus outbox, then the worker.
- **Done when:** a confirmed report can never be lost or shown sealed early, and every Phase 5 test passes against Hardhat.

### Phase 6 — Proof receipts

- **Modify:** `GET /verification` adds `anchor: { root, proof, batch tx, block, block_time }`. `lib/verify.ts` checks the proof in the browser, then makes one `roots(root)` read (legacy rows: `verify()` at their own address). The Seal shows three separate results: "File matches its fingerprint", "Included in batch #n" and "Batch root found on the public record".
- **Create:** `frontend/src/lib/merkle.ts`, tested against `contracts/test/merkle-vectors.json`.
- **Tests:** the TypeScript, Python and Solidity Merkle checks agree on every vector; an offline Python checker verifies a receipt using only its JSON and the file; legacy v1 receipts still verify.
- **Done when:** a batched report can be verified as completely as an individually registered one.

---

## 8. Testing

### 8.1 Contract (Hardhat)

- `anchorRoot`: a registrar succeeds; the owner who is not a registrar, a stranger, a zero root, and the same root twice all revert with the right error.
- The first timestamp survives a second attempt.
- `RootAnchored` carries the root, the registrar and the timestamp.
- `register`/`verify` behave exactly as v1.
- `verifyInclusion` matches every vector and rejects tampered ones.
- The exported `DocumentRegistry.json` matches the compiled contract.

### 8.2 Backend

- Merkle properties (Phase 4).
- Worker state machine with crash injection at each state.
- Session cache: expiry, eviction, and that the role always comes from the token.
- The consent matrix for every new or changed endpoint.
- The no-PHI-in-logs capture test extended to the worker's logs.

### 8.3 RPC budget (regression)

- The call counter from §4.3 wraps the provider in tests. Each budget in §4.2 is an assertion: CI fails if the record load makes any RPC call, or if anchoring a batch exceeds 4 calls plus the shared block-number read.

### 8.4 End to end (Hardhat node)

- Upload → confirm (request returns at once) → worker anchors → status reaches `registered` → receipt → offline proof check → "Check this report" in the browser → stop and restart the node → the startup replay restores the root → the check passes again.

---

## 9. Later, on top of this

In this order. Each reuses the batch and leaf machinery above:

1. Audit-log anchoring (leaf kind `0x02`: each patient's latest log hash, blinded).
2. Public `/verify` page, reusing the Seal and `lib/verify.ts` from Phases 3 and 6 (the file never leaves the device). The doctor's report view gets the same Seal (Plan 03 §4 lists both).
3. Publishing each batch's proofs to IPFS through Pinata: public proof data only, never files.
4. EIP-712 lab signatures and an issuer status list (needs the partner-lab decision in plan 05 §8).
5. Consent receipts (leaf kind `0x03`).

## 10. Risks to note

- The relayer key is the contract owner **today**. Phase 1 fixes that for new deployments; the existing Amoy deployment, if any, keeps the risk until it is retired.
- Hardhat's default keys are public. The chain-id guard in §3.2 stops them being used anywhere but a local node.
- The RPC call counts in §2 and §4.2 are estimates from web3.py's defaults until Phase 2 measures them.
- Polygon's finality depth, Amoy's minimum priority fee, how providers count batched JSON-RPC calls, and the Supabase pooler setting are marked [VERIFY] and must be checked before Phase 5 goes to Amoy.
