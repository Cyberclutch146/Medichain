# MediChain AI — Technical Specification Sheet

> **Version:** 1.1 · **Date:** 18 November 2026 (v1.0: 8 November 2026)
> **Source:** [MediChain_AI_Blueprint.pdf](../reference/MediChain_AI_Blueprint.pdf)
>
> **v1.1 changes:** model strategy updated to Gemma 4 / MedGemma 1.5 / PaddleOCR-VL / BGE-M3; RAG uses typed tools (no LLM SQL); AI module, model gateway and new tables; schema fixes (`observed_at`, `observation_revisions`, `method`, `model_run_id`); salt moved from header to JSON body; visual tokens aligned with DESIGN.md (contrast-corrected); AI evaluation and design quality gates added. Detailed designs live in [docs/ai-ml/](../ai-ml/00-AI-ML-Strategy-and-Roadmap.md) and [docs/design/](../design/01-UI-Design-Systems-Research.md).

---

## 1. System Architecture Overview

```mermaid
graph TD
    subgraph CLIENT["CLIENT TIER"]
        PB["Patient Browser\n(Next.js App)"]
        DB["Doctor/Lab Browser\n(Next.js App)"]
        VF["Verifier Module\n(SHA-256 + viem read-only)"]
    end

    subgraph APP["APPLICATION TIER (Single Trust Boundary)"]
        FA["FastAPI Service\nauth · records · consent · audit\nanalytics · assistant · chain relayer"]
        EW["Extraction Worker\n(OCR · LLM · validation)"]
        CM["Crypto Module\n(AES-GCM · key wrap)"]
        PL["Policy Layer\nevery read = consent check + audit event"]
    end

    subgraph DATA["DATA & EXTERNAL"]
        SP["Supabase Postgres\n+ pgvector"]
        SS["Supabase Storage\n(encrypted blobs)"]
        SA["Supabase Auth (JWT)"]
        LLM["LLM / OCR\n(Gemini demo · Gemma real)"]
        BC["Blockchain Testnet\nDocumentRegistry Contract"]
    end

    PB --> FA
    DB --> FA
    VF -->|"read-only verification\n(no API trust needed)"| BC
    FA --> SP
    FA --> SS
    FA --> SA
    FA --> LLM
    FA --> BC
    EW --> LLM
    EW --> SP
    CM --> SS
```

### Core Principles
1. **All data access passes the policy layer** — consent check → audit write → data
2. **Browser never holds master keys** or relayer wallet
3. **Chain only sees salted commitments** — never identity or content
4. **Verification path reads chain directly** — MediChain cannot forge a "verified" badge

---

## 2. Technology Stack (Pinned)

| Layer | Technology | Version/Notes |
|-------|-----------|---------------|
| **Web App** | Next.js (App Router), TypeScript, Tailwind CSS (v3.4 today → v4), shadcn/ui on Base UI, custom SVG charts (d3-scale), Motion (LazyMotion), NumberFlow, Sonner, TanStack Query | Types generated from OpenAPI; tokens from DTCG JSON ([Design Plan 02](../design/02-Design-System-v2-Implementation-Plan.md)) |
| **API** | FastAPI, Pydantic v2, SQLAlchemy 2 (async) + Alembic, httpx, cryptography, web3.py | Single authorization layer |
| **Worker** | FastAPI BackgroundTasks (hackathon only) → Arq + Redis with idempotency and stale-job reconciler | OCR and AI jobs; sandboxed parser worker |
| **Database** | Supabase Postgres + pgvector ≥ 0.8 (`halfvec`), Supabase Storage (encrypted blobs) | RLS on; see pros-and-cons #1 on service-role bypass |
| **AI** | pdfplumber/pypdfium2 → PaddleOCR-VL; Gemini Flash (synthetic demo only) → self-hosted Gemma 4 26B/31B and MedGemma 1.5 via vLLM; BGE-M3 embeddings; model gateway with `data_class` PHI routing | Schema-constrained JSON; pointer-based extraction ([AI Plan 01](../ai-ml/01-Document-Intelligence-v2.md)) |
| **Blockchain** | Solidity ^0.8.x, Hardhat 3, OpenZeppelin, viem | Contract ~40 lines |
| **Chain** | Polygon Amoy (chain 80002) OR Base Sepolia | Pick ONE |
| **Ops** | GitHub Actions, Sentry free, UptimeRobot | Keepalive cron for Supabase |

---

## 3. Frontend Architecture

### 3.1 Route Structure
```
app/
├── (auth)/          # Login, registration
├── (patient)/       # Patient dashboard, records, analysis, assistant, access
├── (doctor)/        # Doctor dashboard, patient list, summaries, compare
├── (lab)/           # Lab portal, issuance (Phase 2)
├── (admin)/         # Admin panel, institution verification
components/
├── ui/              # shadcn/ui re-themed components
├── seal/            # SealBadge (verified/unregistered/mismatch/issuer-signed)
├── charts/          # TrendChart, RangeBar, CompareView
lib/
├── api/             # Typed client from OpenAPI
├── verify/          # Web Crypto SHA-256 + viem public client
├── format/          # Unit conversion, date formatting
hooks/
styles/
└── tokens.css       # Design tokens
```

### 3.2 Key Design Decisions
- **Server Components** for lists and dashboards; **Client Components** for upload, charts, verifier
- **TanStack Query** against typed client generated from FastAPI's OpenAPI
- **No direct database access** from Next.js
- **Auth:** Supabase Auth session → Bearer token → FastAPI validates
- **Verifier:** Web Crypto SHA-256 + viem public client for chain reads — no secrets

### 3.3 Visual Identity Tokens

> **[DESIGN.md](../../DESIGN.md) is the source of truth.** This table mirrors DESIGN.md v1.1; the blueprint's v1.0 palette (ink `#10222E`, IBM Plex, Source Serif) was superseded by the implemented system. Contrast ratios are from the [token audit](../design/01-UI-Design-Systems-Research.md#8-accessibility-audit-of-current-tokens).

| Token | HEX | Use | Contrast on paper |
|-------|-----|-----|:---:|
| Ink | `#111827` | Primary text, navigation | 16.13 |
| Muted | `#5F6673` *(v1.1; was `#6B7280`)* | Metadata, secondary text | 5.25 |
| Paper | `#F6F4EE` | App background | — |
| Surface | `#FFFFFF` | Sheets, tables | — |
| Rule / Rule-strong | `#E5E7EB` / `#878E9B` *(v1.1)* | Decorative hairlines / form-control borders | — / 3.00 |
| Verdigris | `#1F7A6D` | Primary actions, verified, in-range | 4.70 |
| Verdigris hover | `#186358` | Hover, text on sage | 6.44 |
| Sage | `#DDE8E2` | Verified tint, in-range bands | — |
| Amber | `#B45309` | Caution, needs review | 4.57 |
| Vermilion | `#B91C1C` *(v1.1; was `#DC2626`)* | Out-of-range, mismatch, destructive | 5.88 |
| AI provenance *(proposed)* | `#2B5FA8` | Provenance glyph only (counts toward accent budget) | 5.78 |

**Typography:** Inter (loaded via `next/font`) for UI and headings; Noto Sans Devanagari for Hindi; tabular numerals for all clinical numbers and dates; monospace only for hashes and code.

---

## 4. Backend Architecture

### 4.1 Directory Structure
```
backend/
  app/
    main.py                # App factory, CORS, middleware, error handlers
    core/
      config.py            # Environment-based config
      security.py          # JWT validation, role extraction
      crypto.py            # AES-256-GCM envelope encryption
      policy.py            # can_read(actor, document) — single authorization point
      logging.py           # Structured logging, no PHI
    db/
      session.py           # Async SQLAlchemy session
      models/              # SQLAlchemy models (single source of truth)
      alembic/             # Migration scripts
    modules/
      auth/                # router.py, service.py, repo.py, schemas.py
      users/
      records/
      extraction/
      analytics/
      consent/
      audit/
      chain/
      assistant/
      prescriptions/       # Phase 2
      admin/
    ai/                    # v1.1 — see docs/ai-ml/00 §6.1
      gateway/             # router, data_class policy, providers, model_runs registry
      pipelines/           # document_intel, longitudinal, briefing, assistant, forensics, issuer_qa
      tools/               # typed, policy-checked retrieval functions (no free-form SQL)
      calc/                # deterministic clinical maths (RCV, eGFR, units) — 100% tested
      guards/              # citation/numeric verifier, refusal & red-flag escalation
      prompts/             # versioned templates (hash recorded per run)
      eval/                # gold-set harness, CI entry points
    workers/
      extract.py           # OCR + LLM extraction
      summarise.py         # AI summary generation
      embed.py             # Chunk + embed for pgvector
      anchor.py            # Chain registration
  tests/
    unit/                  # Policy, crypto, normalisation
    api/                   # Consent matrix: every role × every endpoint
    contract/              # Hardhat tests
    eval/                  # Extraction gold set regression
```

### 4.2 Layering
```
Router (HTTP, validation) → Service (rules, transactions) → Repository (queries)
```

Authorization expressed **once** in `policy.py` (`can_read(actor, document)`) and used by every service.

### 4.3 API Conventions
- Base path: `/api/v1`
- Auth: Bearer JWT
- Errors: `{"error": {"code": "...", "message": "...", "request_id": "..."}}`
- Cursor pagination
- `Idempotency-Key` on uploads and chain writes
- Rate limit: 60 req/min per user (10 for auth and AI endpoints)

---

## 5. Encryption & File Storage

| Item | Design |
|------|--------|
| **At rest (file)** | Per-file random 256-bit DEK → AES-256-GCM → ciphertext in private bucket → DEK wrapped with KEK → stored in `documents.enc_dek` |
| **KEK** | MVP: environment secret (rotatable). Production: managed KMS (AWS KMS Mumbai) with per-patient KEKs → crypto-shred by deleting KEK |
| **In transit** | TLS everywhere; HSTS; signed short-lived URLs NOT used for plaintext; API streams decrypted bytes after policy check |
| **Database** | Provider encryption at rest + application encryption for salt and free-text PHI fields |
| **Backups** | Encrypted; restore drill quarterly; retention meets 1-year log requirement |
| **Logs** | No PHI, no file names with identities; user IDs only |

---

## 6. Database Schema (Core Entities)

```mermaid
erDiagram
    users ||--o| patient_profiles : has
    users ||--o| doctor_profiles : has
    users ||--o{ documents : owns
    users ||--o{ consents : "grants/receives"
    institutions ||--o{ doctor_profiles : employs
    institutions ||--o{ documents : issues

    documents ||--o{ chain_registrations : registered
    documents ||--o{ observations : contains
    documents ||--o| summaries : has
    documents ||--o{ chunks : embedded
    observations ||--o{ observation_revisions : "revised by"

    consents ||--o{ consent_documents : covers
    consent_documents }o--|| documents : references

    users ||--o{ access_events : generates
    access_events }o--o{ audit_anchors : "anchored in"

    users ||--o{ prescriptions : "issued by doctor"

    users {
        uuid id PK
        text role
        text email
        text full_name
        text phone
    }

    documents {
        uuid id PK
        uuid patient_id FK
        uuid issuer_inst_id FK
        text category
        text title
        date doc_date
        text storage_path
        bytea enc_dek
        bytea iv
        bytea salt_enc
        bytea commitment
        text status
    }

    observations {
        uuid id PK
        uuid document_id FK
        uuid patient_id FK
        text analyte_code
        float value_num
        text unit
        float ref_low
        float ref_high
        text flag
        timestamptz observed_at
        text method
        float confidence
        int source_page
        jsonb bbox
        bool user_corrected
        uuid model_run_id FK
    }

    observation_revisions {
        bigserial id PK
        uuid observation_id FK
        int revision
        float value_num
        text unit
        text reason
    }

    consents {
        uuid id PK
        uuid patient_id FK
        uuid grantee_id FK
        text purpose
        timestamptz starts_at
        timestamptz expires_at
        timestamptz revoked_at
    }

    access_events {
        bigserial id PK
        timestamptz ts
        uuid actor_id
        uuid patient_id
        uuid document_id
        text action
        uuid consent_id
        bytea prev_hash
        bytea event_hash
    }

    chain_registrations {
        uuid id PK
        uuid document_id FK
        text network
        text contract
        text tx_hash
        int block
        timestamptz block_time
    }
```

### Key Design Notes
- **Observations** are the analytic spine — index `(patient_id, analyte_code, observed_at)`
- **Access events** are append-only and hash-chained: `event_hash = sha256(prev_hash ‖ canonical(event))`
- **RLS** on every patient-scoped table as defense in depth
- **Migrations** via Alembic only; schema defined once in SQLAlchemy models
- **FHIR** `jsonb` column on observations/documents for ABDM exports (Phase 2)
- **v1.1:** `observed_at` (from collection/report date) and `method` are now explicit columns; original vs corrected values live in `observation_revisions` (closes pros-and-cons #2, #3); every observation records the `model_run_id` that produced it
- **Audit-chain concurrency:** appends are serialised per patient (advisory lock or `SELECT … FOR UPDATE` on the chain head) with canonical JSON serialisation (sorted keys, UTC ISO-8601, no floats) so two simultaneous events cannot fork the chain (pros-and-cons #7)
- **AI tables** (`analyte_catalog`, `lab_reference_ranges`, `extraction_candidates`, `document_signals`, `access_anomalies`, `briefs`, `care_plans`, `model_runs`) are specified in the [AI/ML plans](../ai-ml/00-AI-ML-Strategy-and-Roadmap.md#62-new--changed-data-entities-summary--full-ddl-in-each-plan)

---

## 7. Core API Endpoints

| Method | Path | Role | Purpose |
|--------|------|------|---------|
| `POST` | `/auth/session/exchange` | any | Validate Supabase JWT, return profile + role |
| `GET/PATCH` | `/me` | any | Profile |
| `POST` | `/documents` | patient, lab | Create document + upload (multipart); returns `id, status=processing` |
| `GET` | `/documents` | patient | List with filters (category, date, verified) |
| `GET` | `/documents/{id}` | patient, consented doctor | Metadata; writes audit event |
| `GET` | `/documents/{id}/file` | patient, consented doctor | Exact original decrypted bytes (no content-encoding/transforms); policy + audit. **v1.1:** salt is returned in the JSON body of `/verification`, not a loggable header |
| `GET` | `/documents/{id}/extraction` | patient, consented doctor | Observations, confidence, summary |
| `PATCH` | `/observations/{id}` | patient | Correct a value; stores original |
| `POST` | `/documents/{id}/confirm` | patient | Confirm extraction; triggers chain registration |
| `GET` | `/documents/{id}/verification` | patient, doctor | Stored commitment, tx, block time |
| `GET` | `/analytics/series` | patient, consented doctor | `?analyte=&from=&to=` → time series with ranges |
| `GET` | `/analytics/compare` | patient, consented doctor | `?a=&b=` → deltas |
| `POST` | `/assistant/query` | patient, consented doctor | `{question, context_ids[]}` → answer + citations |
| `POST` | `/consents` | patient | Grant: grantee, document_ids[], expires_at, purpose |
| `DELETE` | `/consents/{id}` | patient | Revoke (immediate) |
| `GET` | `/consents` | patient, doctor | List active/expired |
| `GET` | `/access-log` | patient | Filterable timeline of access events |
| `GET` | `/doctor/patients` | doctor | Patients with active consent |
| `GET` | `/doctor/patients/{id}/summary` | doctor | One-page trend summary (JSON; PDF export) |
| `POST` | `/lab/documents` | lab | Issue signed report (Phase 2) |
| `POST` | `/prescriptions` | doctor | Create, sign, anchor (Phase 2) |
| `GET` | `/prescriptions/{id}/verify` | public + token | QR verification (Phase 2) |
| `POST` | `/emergency/requests` | verified clinician | Break-glass (Phase 3) |
| `GET` | `/admin/events` | admin | Anomalies, institution approval |

> **v1.1 AI/ML endpoints** (pipeline events, candidate resolution, forensic signals, significance, briefs, assistant v2, translation, consent drafts, access alerts, lab QA) are listed in [README §9](../../README.md#planned-aiml-endpoints-v11) and specified in each AI plan.

### Role-Based Access

| Role | Can | Cannot |
|------|-----|--------|
| **patient** | Everything on own data; grant/revoke; export | See other patients |
| **doctor** | Read consented documents until expiry; issue Rx; request emergency access | Read outside consent; delete patient data |
| **lab** | Issue documents to patients; view own issuance audit | Read patient records after issuing (unless granted) |
| **admin** | Verify institutions; view anomaly queue; no PHI access by default | Open document files (break-glass dual approval only) |

### Error Handling
- `400` validation, `401` auth, `403` policy (never reveal existence), `404`, `409` conflict
- `422` extraction failure, `429` rate limit, `502` provider/chain failure
- Chain writes retried with backoff; "pending" state never blocks user

---

## 8. AI/ML Pipeline

### 8.1 Document Intelligence Pipeline (10 Stages)

```mermaid
flowchart LR
    S1["1. Upload\n+ Encrypt"] --> S2["2. Text Layer?\npdfplumber"]
    S2 -->|"yes"| S4["4. Structure\nJSON Schema"]
    S2 -->|"no"| S3["3. OCR/Vision\nPaddleOCR or VLM"]
    S3 --> S4
    S4 --> S5["5. Validate\nUnits, Bounds, LOINC"]
    S5 --> S6["6. Human Confirm\nFlagged Values"]
    S6 --> S7["7. Persist\nObservations + FHIR"]
    S7 --> S8["8. Summarize\n(validated data only)"]
    S7 --> S9["9. Chunk + Embed\npgvector"]
    S7 --> S10["10. Register\nCommitment on Chain"]
```

> [!IMPORTANT]
> **Stage 6 (Human Confirm)** is what makes the system safe. Low-confidence or out-of-range values block "Save" until confirmed.

### 8.2 Extraction JSON Schema

```json
{
  "report": {
    "lab_name": "str",
    "report_date": "YYYY-MM-DD",
    "patient_name_present": "bool"
  },
  "observations": [{
    "name": "str",
    "value": "number|null",
    "value_text": "str|null",
    "unit": "str|null",
    "ref_low": "number|null",
    "ref_high": "number|null",
    "lab_flag": "H|L|N|null",
    "page": "int",
    "bbox": "[x0, y0, x1, y1]"
  }]
}
```

### 8.3 OCR Strategy

| Engine | Accuracy | Use Case |
|--------|----------|----------|
| **PDF text layer** (pdfplumber) | Exact | Try first; most lab PDFs are digital |
| **PaddleOCR-VL** (0.9B VLM) | ≈ 80 on olmOCR-Bench (paper/aggregators) `[VERIFY on our gold set]` | Self-hosted default for scans and photos (layout + tables + bboxes) |
| **PP-OCRv5 recogniser** | CER 0.111 on Indian reports (blueprint figure) | Second engine for crop re-read verification |
| **Compact VLM** (Gemini Flash) | Best on noisy reports | Hackathon demo on synthetic photos only |
| **Tesseract 5** | CER 0.189 | Fallback for clean scans only |

### 8.4 RAG Architecture

```mermaid
flowchart LR
    Q["Question + Actor"] --> P["Policy: Resolve\nAuthorized Doc Set"]
    P --> PL["Planner LLM:\nChoose Tools\n(no data access)"]
    PL --> SQL["Typed Tools:\nget_series · compare_reports · get_significance\n(scope handle; no LLM-written SQL)"]
    PL --> VEC["Vector Tool:\nReport Text Chunks\n(patient_id filter)"]
    SQL --> ANS["Answer LLM:\nOnly Retrieved Context\nMust Cite IDs"]
    VEC --> ANS
    ANS --> G["Output Guard:\nRefuse Diagnosis,\nDosing, Other Patients"]
    G --> VER["Verifier:\nnumbers & dates ⊂ cited sources\n→ release sentence"]
```

> v1.1: the "SQL tool" is a catalogue of typed, parameterised, policy-checked functions; the model never writes SQL. Answers stream sentence-by-sentence only after verification. Full design: [AI Plan 04](../ai-ml/04-Patient-Assistant-Multilingual-Voice.md).

### 8.5 Model Strategy

| Stage | Hackathon (Synthetic Only) | Real Data |
|-------|--------------------------|-----------|
| Layout/OCR | pdfplumber → free-tier VLM | pdfplumber → PaddleOCR-VL (self-hosted) |
| Extraction | Gemini Flash-class (free tier) | Gemma 4 26B MoE (Apache 2.0, released Apr 2026) via vLLM with JSON-schema decoding, or paid zero-retention API |
| Summaries/Chat/Brief phrasing | Gemini Flash-class | MedGemma 1.5 or Gemma 4 31B, privately hosted — choose by gold-set benchmark |
| Embeddings | Free-tier embedding model | BGE-M3 (1024-d, multilingual) self-hosted → `halfvec(1024)` |
| Translation / speech | Hosted API on synthetic text | Self-hosted IndicTrans-family / Sarvam / IndicASR `[VERIFY licences]` |
| Evaluation | 10 synthetic reports | **≥ 200-report** stratified gold set with double annotation (replaces the 50-report set — pros-and-cons #13) |

All calls go through a **model gateway** that enforces `data_class` routing (PHI never to free tiers) and records a `model_runs` row ([AI Plan 06](../ai-ml/06-MLOps-Evaluation-and-Governance.md)).

### 8.6 AI/ML Expansion

The pipeline above is extended by seven implementation plans covering 34 capabilities — pointer-based extraction with conformal confidence, Reference Change Value analytics, a verified clinician brief, multilingual/voice assistant, forensic trust signals, audit anomaly detection, and lab pre-issuance QA. Start at the [AI/ML Strategy & Roadmap](../ai-ml/00-AI-ML-Strategy-and-Roadmap.md).

---

## 9. Blockchain Implementation

### 9.1 What Goes Where

| Data | On-Chain | Off-Chain | Why |
|------|----------|-----------|-----|
| Document file | ❌ | Encrypted in storage | Size, privacy, DPDP erasure |
| Commitment `keccak256(sha256 ‖ salt)` | ✅ | Also in DB | Tamper evidence |
| Registrar address + timestamp | ✅ | Mirror in DB | Independent timestamp |
| Issuer identity/signature | Address only | Institution details in DB | Verify origin, protect patients |
| Consents & revocations | ❌ | DB + audit log | Server enforces access |
| Audit-log Merkle root | ✅ (periodic) | Full log in DB | Detect silent edits to history |
| Patient identity | ❌ | Encrypted DB | Privacy |

### 9.2 Smart Contract (DocumentRegistry)

```solidity
// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;
import "@openzeppelin/contracts/access/Ownable.sol";

contract DocumentRegistry is Ownable {
    struct Entry { address registrar; uint64 timestamp; }

    mapping(bytes32 => Entry) public entries;      // commitment => entry
    mapping(address => bool) public issuers;       // verified labs/doctors

    event Registered(bytes32 indexed commitment, address indexed registrar, uint64 ts);
    event RootAnchored(bytes32 indexed root, uint64 ts);

    constructor() Ownable(msg.sender) {}

    function setIssuer(address a, bool ok) external onlyOwner {
        issuers[a] = ok;
    }

    function register(bytes32 c) external {
        require(entries[c].timestamp == 0, "exists");
        entries[c] = Entry(msg.sender, uint64(block.timestamp));
        emit Registered(c, msg.sender, uint64(block.timestamp));
    }

    function anchorRoot(bytes32 root) external onlyOwner {
        emit RootAnchored(root, uint64(block.timestamp));
    }

    function verify(bytes32 c) external view returns (bool ok, address who, uint64 ts) {
        Entry memory e = entries[c];
        return (e.timestamp != 0, e.registrar, e.timestamp);
    }
}
```

> [!WARNING]
> **As built (20 Nov 2026):** [`contracts/src/DocumentRegistry.sol`](../../contracts/src/DocumentRegistry.sol) differs from this sketch. `register()` is limited to allowed `registrars` (the relayer); zero and duplicate commitments revert with custom errors; `anchorRoot()` stores roots; there's no OpenZeppelin dependency. **v2 (28 Nov 2026):** `anchorRoot()` is registrar-only and writes each root once, and `verifyInclusion()` checks Merkle proofs ([plan 06 §3](./06-Blockchain-Implementation-Plan.md#3-contract-documentregistry-v2)). It is compiled and tested with Hardhat; the backend also runs the exported artifact on an in-process EVM (eth-tester). Still open: pause switch, ownership transfer, EIP-712 `registerSigned`.
>
> This is a design sketch, not audited code. Add: pause switch, tests for duplicate/zero commitments, and `registerSigned(commitment, issuedAt, signature)` EIP-712 variant for lab/doctor signing. Also: `register()` does not enforce `issuers[msg.sender]`, and `anchorRoot()` should store roots, not only emit events (pros-and-cons #4–6). Until signed issuance exists, the UI uses the [trust ladder](../ai-ml/05-Trust-Safety-and-Security-ML.md#2-trust-ladder-how-signals-combine-in-the-ui) and never claims origin for unsigned uploads.

### 9.3 Registration & Verification Flow

```mermaid
sequenceDiagram
    participant U as Patient/Lab Browser
    participant API as FastAPI
    participant S as Storage
    participant C as Contract

    Note over U,C: Registration Flow
    U->>API: Upload file + sha256 (client-computed)
    API->>API: Recompute sha256, generate random 32-byte salt
    API->>S: AES-GCM encrypt, store blob
    API->>C: register(commitment) via relayer
    C->>API: tx hash, block time (event)
    API->>U: status: verified + seal

    Note over U,C: Verification Flow (later)
    U->>API: GET file + salt (consent + audit)
    U->>U: commitment = keccak256(sha256(file) ‖ salt)
    U->>C: viem read: entries(commitment)
    C->>U: registrar, timestamp
    U->>U: Compare → Match/Mismatch
```

### 9.4 Gas Optimization
- Register only after patient confirms — **once per document**
- No transaction for grants, revokes, reads, or chat
- **Production:** Batch commitments into Merkle root per hour/day; per-document proofs stored off-chain
- Relayer pays gas; hot key in secrets manager with daily spend cap
- **Estimated gas:** 50,000-80,000 per registration transaction

---

## 10. Deployment Infrastructure

### Hackathon (₹0)

| Component | Platform | Limitations |
|-----------|----------|-------------|
| Frontend | Vercel Hobby | Non-commercial only; 100 GB transfer |
| Backend | Render Free | 512 MB RAM; sleeps after 15 min |
| Database + Auth + Storage | Supabase Free | 500 MB DB; 1 GB files; pauses after ~1 week |
| Blockchain | Polygon Amoy / Base Sepolia faucets | Testnet; no real value |
| AI | Gemini Free Tier | Synthetic data ONLY |

### Production (~50K users)

| Component | Spec | Monthly Cost (₹) |
|-----------|------|-----------------|
| Managed Postgres (HA + replica) | Indian region, PITR backups | 40,000 - 80,000 |
| Application compute | 2-4 API + worker instances, autoscaling | 30,000 - 60,000 |
| Object storage + CDN | 1-5 TB encrypted | 5,000 - 15,000 |
| KMS, secrets, WAF, DDoS | Per-patient KEKs, rotation | 15,000 - 30,000 |
| Logging + monitoring | 1-year retention (DPDP) | 20,000 - 40,000 |
| AI inference | Self-hosted GPU or private API — see bottom-up model in [AI Plan 06 §8](../ai-ml/06-MLOps-Evaluation-and-Governance.md#8-bottom-up-cost-model) | 30,000 - 1,00,000 *(top-down; to be replaced by benchmark)* |
| Blockchain | Batched mainnet L2 + RPC plan | 5,000 - 20,000 |

---

## 11. Testing Strategy

| Test Type | Scope | Tools |
|-----------|-------|-------|
| **Unit** | Policy, crypto, normalisation | pytest |
| **API** | Consent matrix: every role × every endpoint | pytest + httpx |
| **Contract** | Hardhat tests (register, verify, duplicate, zero commitment) | Hardhat 3 |
| **Extraction Regression** | ≥ 200-report stratified gold set; per-analyte accuracy; conformal auto-accept bound ≤ 1% | Custom eval harness (CI-gated) |
| **Calculators** | RCV, eGFR, eAG, unit conversions vs published examples | pytest + property-based tests |
| **Verifier** | 500 seeded wrong-number/direction/advice narratives → 100% rejected | pytest |
| **LLM regression** | Assistant/brief/translation gold sets | DeepEval or Promptfoo |
| **E2E** | Demo path end-to-end | Playwright |
| **Adversarial** | ≥ 30 prompt-injection payloads (en/hi/Hinglish, hidden text, metadata) + ≥ 50 advice-seeking prompts | Inspect AI / Promptfoo red-team |
| **Forensics** | Clean vs edited PDF corpus (5 generators × 10 edit methods) | Custom harness |
| **UI quality** | Token contrast gate, axe-core, visual regression, reduced-motion snapshots | Playwright + axe + contrast script |

