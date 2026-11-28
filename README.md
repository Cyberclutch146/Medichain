# MediChain AI

> **A Decentralised, AI-Powered Healthcare Records and Intelligence Ecosystem**  
> *Provably unaltered medical records, transparent patient-controlled consent, and clinician-ready longitudinal intelligence.*

[![Status](https://img.shields.io/badge/Status-Frontend%20Prototype%20%2B%20Blueprint-blue?style=flat-square)](#project-status)
[![DPDP](https://img.shields.io/badge/DPDP%20India-Designed%20For%20Readiness-emerald?style=flat-square)](#10-security-privacy--regulatory-compliance-dpdp--abdm)
[![ABDM Target](https://img.shields.io/badge/ABDM-M1%20%26%20M3%20Target-orange?style=flat-square)](#22-why-medichain-ai-does-not-compete-with-abdm)
[![Stack](https://img.shields.io/badge/Stack-Next.js%20%7C%20FastAPI%20%7C%20Supabase%20%7C%20Polygon-purple?style=flat-square)](#41-technology-stack-at-a-glance)

---

## Project Status

> **21 November 2026.** The **frontend prototype** (Next.js landing page + patient dashboard) is in [`frontend/`](./frontend); the **FastAPI backend** and the registry contract are in [`backend/`](./backend/README.md) and [`contracts/`](./contracts). The dashboard runs on synthetic mock data, or on the local API. The model-based AI pipeline is **designed but not yet built**. Everything below marked *planned* describes the target system.

| Area | State | Where |
|:---|:---|:---|
| Public landing page | ✅ Editorial art direction, Motion, real in-browser SHA-256 tamper test | [`frontend/src/components/marketing`](./frontend/src/components/marketing) (route group `src/app/(marketing)`) |
| Patient dashboard | ✅ Prototype in the same visual system: photo masthead, HbA1c trend, reports ledger, report sheet with range bars, consent with an access log, and an “Ask about your results” panel with cited answers. Mock data; uploads are added **unverified** | [`frontend/src/app/dashboard`](./frontend/src/app/dashboard) |
| Frontend tests | ✅ 76 Vitest tests (logic, components, axe-core) | `cd frontend && npm test` |
| Product, technical & implementation docs | ✅ v1.1 | [`docs/foundation/`](./docs/foundation/02-PRD.md), [docs map](./docs/README.md) |
| AI/ML expansion plans (8 docs) | ✅ Proposed | [`docs/ai-ml/`](./docs/ai-ml/00-AI-ML-Strategy-and-Roadmap.md) |
| Design research, system, motion & AI UX plans (6 docs) | ✅ Plans 05 and 06 implemented; 01–04 proposed | [`docs/design/`](./docs/design/01-UI-Design-Systems-Research.md) |
| FastAPI backend: auth, users, encrypted documents, consent, hash-chained audit log, chain registration | ✅ Nine slices (incl. rule-based extraction of text PDFs, series, compare, RCV significance, the doctor summary and a rules-only assistant), 94 tests (SQLite in tests; Supabase Postgres in production); local demo with seed data; OCR, LLM features and workers still planned | [`backend/`](./backend/README.md) |
| `DocumentRegistry.sol` + relayer | ✅ Contract (v2, Hardhat tests), relayer and verification route; batched anchoring not built; not yet deployed to Amoy | [`contracts/`](./contracts/src/DocumentRegistry.sol) |
| AI coding agent rules | ✅ | [`AGENTS.md`](./AGENTS.md) |

**New here?** Read the [documentation map](./docs/README.md) for the recommended reading order. **Want to see it running?**

```bash
cd frontend && npm install && npm run dev   # then open http://localhost:3000 and /dashboard
```

---

## 📑 Table of Contents

1. [Executive Overview & Vision](#1-executive-overview--vision)
2. [Market Context & The Indian Digital Health Landscape](#2-market-context--the-indian-digital-health-landscape)
3. [The Product Wedge (What MediChain AI Is & Isn't)](#3-the-product-wedge-what-medichain-ai-is--isnt)
4. [System Architecture & Core Principles](#4-system-architecture--core-principles)
5. [The Three Pillars](#5-the-three-pillars)
   - [5.1 Web2 Application & Backend](#51-web2-application--backend)
   - [5.2 AI/ML Document Intelligence & RAG](#52-aiml-document-intelligence--rag)
   - [5.3 Web3 Cryptographic Trust & Verification](#53-web3-cryptographic-trust--verification)
   - [5.4 AI/ML Expansion Roadmap (34 capabilities)](#54-aiml-expansion-roadmap-34-capabilities)
6. [Personas & End-to-End User Journeys](#6-personas--end-to-end-user-journeys)
7. [UI/UX Design Specification & Visual Identity](#7-uiux-design-specification--visual-identity)
   - [7.4 Design System v2, Motion & AI Interaction Patterns](#74-design-system-v2-motion--ai-interaction-patterns)
8. [Database Schema & Data Models](#8-database-schema--data-models)
9. [REST API Specification](#9-rest-api-specification)
10. [Security, Privacy & Regulatory Compliance (DPDP & ABDM)](#10-security-privacy--regulatory-compliance-dpdp--abdm)
11. [Architectural Decision Records (ADRs)](#11-architectural-decision-records-adrs)
12. [Repository & Project Directory Structure](#12-repository--project-directory-structure)
13. [Getting Started & Local Development Setup](#13-getting-started--local-development-setup)
14. [Testing & Verification Strategy](#14-testing--verification-strategy)
15. [Implementation Roadmaps](#15-implementation-roadmaps)
    - [Roadmap A: 36-Hour Hackathon MVP](#roadmap-a-36-hour-hackathon-mvp)
    - [Roadmap B: 9–15 Month Production Roadmap](#roadmap-b-915-month-production-roadmap)
    - [Roadmap C: AI/ML & Design System Tracks](#roadmap-c-aiml--design-system-tracks)
16. [Cost Analysis & Infrastructure Economics](#16-cost-analysis--infrastructure-economics)
17. [Guidelines for AI Coding Agents (AGENTS.md)](#17-guidelines-for-ai-coding-agents-agentsmd)
18. [Disclaimers & Source Notes](#18-disclaimers--source-notes)
19. [Documentation Map](#19-documentation-map)

---

## 1. Executive Overview & Vision

Healthcare documentation today is deeply fragmented across paper binders, diagnostic portals, WhatsApp attachments, and disconnected electronic medical record (EMR) silos. Patients cannot easily trace chronological biomarker trends or understand out-of-range clinical parameters, clinicians are forced to scan through unformatted PDF stacks within 8-minute consult windows, and there is zero cryptographic certainty that an uploaded diagnostic PDF has not been altered or backdated.

**MediChain AI** solves this through a unified, patient-centric ecosystem:
- **Unified Patient Vault:** Longitudinal storage where diagnostic reports and prescriptions are decrypted on-demand under strict patient consent.
- **AI-Powered Clinical Extraction & Synthesis:** OCR and Vision-Language models extract lab parameters into validated, standardized FHIR-compatible observation vectors, charting historical deltas and generating doctor-ready one-page summaries.
- **Cryptographic Document Anchoring:** SHA-256 salted commitments anchored on public EVM blockchains establish non-repudiation and tamper evidence without violating privacy laws or exposing patient health information (PHI).
- **Radical Access Transparency:** Append-only, cryptographic hash-chained audit trails giving patients real-time, plain-language visibility into exactly who viewed what file, for what purpose, and under which consent window.

```mermaid
flowchart LR
    A["Patient / Lab\n(Uploads Document)"] --> B["Client-Side SHA-256\n+ AES-256-GCM Encryption"]
    B --> C["FastAPI Policy Boundary\n(Authorization + Audit Log)"]
    C --> D["AI Document Pipeline\n(Extraction, Plausibility & Validation)"]
    D --> E["Patient Review & Confirmation\n(Human-in-the-Loop)"]
    E --> F["Blockchain Anchor\n(Salted Keccak256 Commitment)"]
    E --> G["Longitudinal Analytics\n(Biomarker Trends & Deltas)"]
    F --> H["Independent Verifier\n(Tamper Detection via viem)"]
    G --> I["Clinician One-Pager\n(Source-Linked Trends)"]
```

---

## 2. Market Context & The Indian Digital Health Landscape

### 2.1 The Ayushman Bharat Digital Mission (ABDM) Reality
India's digital health infrastructure has achieved unprecedented scale:
- **96+ Crore ABHA Numbers** generated as of late 2026.
- **100+ Crore Health Records** linked across hospitals, diagnostic labs, and state registries.
- **5.47+ Lakh Registered Healthcare Facilities** on the Health Facility Registry (HFR).
- **10.5+ Lakh Registered Healthcare Professionals** on the Healthcare Professionals Registry (HPR).
- **Aarogya Setu 2.0:** Launched on 29 June 2026 by the National Health Authority (NHA) as a public Personal Health Record (PHR) featuring ABHA integration, AI health summaries, and Google Gemma 4-powered lab digitization via the open Medical Data Toolkit.

### 2.2 Why MediChain AI Does Not Compete With ABDM
ABDM establishes that **health records remain federated with the creator** (hospital/lab) and move strictly through time-bound, patient-revocable consent artifacts. Building another simple "PDF locker + AI summary" is redundant—it is already state-backed and free.

Instead, MediChain AI positions itself as the **interoperable trust and clinician synthesis layer**:
1. **ABDM M1 Alignment:** Seamless ABHA authentication and profile linking.
2. **ABDM M3 (HIU) Alignment:** Consuming consent-based health data transfers and generating structured longitudinal analytics that legacy EMRs cannot compile.
3. **Closing the Authenticity Gap:** While standard PHRs accept any user-uploaded PDF blindly, MediChain AI provides cryptographic proof of integrity and origin.

---

## 3. The Product Wedge (What MediChain AI Is & Isn't)

### 3.1 The Wedge
The strategic entry point is **Verifiable Chronic Condition Records & Clinician Workflow**:
- Targeting chronic-illness patients (diabetes, renal, cardiac, thyroid) who accumulate multi-year lab reports across disparate diagnostic providers.
- Giving consulting physicians a **1-page synthesized trend sheet** before the consultation begins, with every historical data point clickable to its original verified PDF bounding box.

### 3.2 Feature Matrix vs Competitors

| Dimension | Aarogya Setu 2.0 | Eka Care | HealthPlix / Practo | MediChain AI |
|:---|:---:|:---:|:---:|:---:|
| **Patient PHR** | Yes (Free) | Yes (Free) | EMR / Booking Silo | **Yes (Free, Patient-Owned)** |
| **ABDM Alignment** | Native Gov Platform | Approved Private PHR | Doctor EMR Focused | **Phase 2 (M1 Auth, M3 HIU)** |
| **AI Extraction** | Gemma 4 + Toolkit | Proprietary API | Basic Notes / EMR | **PaddleOCR / VLM + Plausibility Bounds** |
| **Extraction Confirm Gate** | Undocumented | Partial | N/A | **Mandatory Human-in-the-Loop** |
| **Cryptographic Tamper-Evidence** | None | None | None | **Core: Salted Blockchain Commitments** |
| **Signed Issuer Non-Repudiation** | None | None | None | **Core: EIP-712 Lab/Doctor Signatures** |
| **Patient-Facing Access Log** | Basic Consent State | Undocumented | None | **Append-Only Hash Chained Log** |
| **Clinician 1-Page Synthesis** | General Insights | Doctor EMR View | Doctor Prescription View | **Cross-Provider Longitudinal Delta Sheet** |
| **Self-Hostable Privacy Pipeline** | Partial (Open Toolkit) | Closed SaaS | Closed SaaS | **Fully Decoupled Open-Source Pipeline** |

### 3.3 Explicit Non-Goals
- ❌ **No Automated Medical Diagnosis:** MediChain AI provides structured descriptive intelligence, never diagnostic verdicts or drug dosing instructions.
- ❌ **No Health Data on Public Blockchains:** Zero PHI, zero ciphertext, zero patient identities ever touch a blockchain transaction or event log.
- ❌ **No Unverified Data Overwrites:** Extracted parameters are never committed to permanent analytical storage without explicit human confirmation.

---

## 4. System Architecture & Core Principles

```mermaid
graph TB
    subgraph CLIENT_TIER["Client Tier (Web & Mobile)"]
        PA["Patient Client\n(Next.js App Router)"]
        DA["Doctor Workspace\n(Next.js App Router)"]
        VO["Browser Verifier\n(Web Crypto SHA-256 + viem)"]
    end

    subgraph POLICY_BOUNDARY["Application Tier (Single Trust Boundary)"]
        API["FastAPI Core Service\n(Routing, Pydantic v2, CORS, Rate Limiting)"]
        POL["Policy Engine (policy.py)\ncan_read() / can_write() Authorization"]
        AUD["Audit Logger (audit.py)\nCryptographic Append-Only Hash Chain"]
        CRY["Envelope Crypto Engine (crypto.py)\nAES-256-GCM + Per-Patient KEK"]
        REL["Blockchain Relayer Service\n(Gas-Capped EIP-1559 Relayer)"]
    end

    subgraph WORKERS["Asynchronous AI & Ingestion Workers"]
        PDF["PDF Parser (pdfplumber)"]
        OCR["PaddleOCR / Vision-LLM Fallback"]
        VAL["Validation Engine\n(LOINC, Plausibility Bounds, Whitelist)"]
        RAG["RAG Service\n(SQL Observation Tool + pgvector Semantic Tool)"]
    end

    subgraph PERSISTENCE["Data & Infrastructure Tier"]
        SUPA_AUTH["Supabase Auth (JWT)"]
        SUPA_DB["PostgreSQL 16 + pgvector"]
        SUPA_STORE["Encrypted Object Storage (Private Bucket)"]
        CHAIN["EVM Testnet (Polygon Amoy)\nDocumentRegistry.sol"]
    end

    PA -->|Bearer JWT| API
    DA -->|Bearer JWT| API
    API --> POL
    POL --> AUD
    POL --> CRY
    CRY --> SUPA_STORE
    API --> SUPA_DB
    API --> SUPA_AUTH
    API --> WORKERS
    API --> REL
    REL -->|"register(commitment)"| CHAIN
    VO -->|"Direct RPC Read (No API Trust)"| CHAIN
```

### 4.1 Technology Stack at a Glance

| Layer | Current (prototype) | Target |
|:---|:---|:---|
| Frontend | Next.js 15.5 (App Router; `postcss` pinned to the patched 8.5 line via `overrides`), React 19, Tailwind CSS 3.4, `next/font` (Source Serif 4, IBM Plex Sans & Mono), Motion with LazyMotion (landing page only; the dashboard's motion is CSS), lucide-react; Vitest, Testing Library, axe-core | + Tailwind v4 and the DTCG token pipeline, shadcn/ui on Base UI — [Design Plan 02](./docs/design/02-Design-System-v2-Implementation-Plan.md) |
| Backend | FastAPI, Pydantic v2, SQLAlchemy 2 async, Alembic, PyJWT (Supabase tokens), `cryptography` (AES-256-GCM), web3.py; pytest with eth-tester | + Arq/Redis jobs, extraction and AI pipelines |
| Data | Mock data in `frontend/src/data` | Supabase Postgres 16 + pgvector (`halfvec`), private encrypted storage |
| AI/ML | Not built; uploads are added unverified and values are never invented | Model gateway with PHI routing; self-hosted Gemma 4 / MedGemma 1.5 / PaddleOCR-VL / BGE-M3 (India region) — [AI Strategy §7](./docs/ai-ml/00-AI-ML-Strategy-and-Roadmap.md#7-model-strategy-november-2026) |
| Web3 | Mock receipts in the dashboard; the landing tamper test hashes for real in the browser | Solidity `DocumentRegistry` on Polygon Amoy, viem browser verifier |

### 4.2 Architectural Tenets
1. **Single Policy Enforcement Point:** Every file read, observation query, or extraction result must evaluate `policy.py:can_read(actor, document)` before data access is granted.
2. **Envelope Encryption by Default:** Storage leaks cannot reveal health records. Files are encrypted with random per-document keys (DEK) wrapped under patient-level key encryption keys (KEK).
3. **Decoupled Verification Path:** The verifier in the browser reads the EVM blockchain contract directly over public RPCs; it never trusts the MediChain backend to validate document integrity.
4. **Append-Only Auditability:** Read access events are hash-chained (`event_hash = SHA256(prev_hash || canonical_event)`) and periodically anchored to the blockchain via Merkle roots.

---

## 5. The Three Pillars

```mermaid
flowchart TD
    subgraph P1["Pillar 1: Web2 Foundation"]
        W1["Next.js App Router"]
        W2["FastAPI Async Service"]
        W3["Supabase Auth + Postgres + Storage"]
        W4["Row Level Security (RLS)"]
    end

    subgraph P2["Pillar 2: AI/ML Intelligence"]
        A1["Dual-Mode Extraction (Digital vs Scan)"]
        A2["JSON Schema Structuring"]
        A3["Clinical Bounds & LOINC Validation"]
        A4["Human-in-the-Loop Confirmation"]
        A5["Grounded Dual-Engine RAG"]
    end

    subgraph P3["Pillar 3: Web3 Cryptographic Trust"]
        B1["DocumentRegistry.sol Contract"]
        B2["Salted Commitments (Keccak256)"]
        B3["EIP-712 Issuer Signatures"]
        B4["Browser-Side Independent Verifier"]
        B5["Audit Log Merkle Anchoring"]
    end

    P1 --- P2 --- P3
```

### 5.1 Web2 Application & Backend
- **Frontend Framework:** Next.js (TypeScript, React 19, Tailwind CSS, shadcn/ui). Server components handle layout and initial data waterfalls; client components manage interactive canvas previews, charts, and Web Crypto APIs.
- **Backend Framework:** Python 3.12+ FastAPI with async SQLAlchemy 2.0 and Pydantic v2. Provides high-throughput async processing and native bindings to Python medical and ML libraries.
- **Storage & Relational Tier:** Supabase managed PostgreSQL equipped with `pgvector` for embedding search and private encrypted buckets for ciphertext storage.

### 5.2 AI/ML Document Intelligence & RAG
The extraction engine operates on a fail-safe 10-stage processing pipeline:

```mermaid
flowchart LR
    S1["1. File Ingestion\n& AES-256 Encrypt"] --> S2{"2. Digital PDF\nText Layer?"}
    S2 -- Yes --> S4["4. Structured Schema\nPrompting (LLM)"]
    S2 -- No --> S3["3. PaddleOCR-VL /\nVision Model (VLM)"]
    S3 --> S4
    S4 --> S5["5. Plausibility Bounds\n& LOINC Mapping"]
    S5 --> S6{"6. Flagged Values or\nConfidence < 0.85?"}
    S6 -- Yes --> S7["7. Mandatory Human\nConfirmation UI"]
    S6 -- No --> S8["8. Persist Observations\n+ FHIR Export"]
    S7 --> S8
    S8 --> S9["9. Longitudinal Trends\n& Plain Summary"]
    S8 --> S10["10. Register Salted Hash\non Blockchain"]
```

#### Dual-Engine Grounded RAG Assistant
1. **Deterministic Structured Engine (typed tools):** Quantitative questions (e.g., *"How has my HbA1c shifted over the last 9 months?"*) call typed, parameterised, policy-checked functions (`get_series`, `compare_reports`, `get_significance`) over verified `observations`. The LLM **never writes SQL** ([AI Plan 04 §2.2](./docs/ai-ml/04-Patient-Assistant-Multilingual-Voice.md#22-typed-tool-catalogue-rule-r6--no-free-form-sql)).
2. **Semantic Text Engine (pgvector):** Unstructured clinical notes, sonography impressions, and discharge summaries are chunked from the layout IR and embedded (BGE-M3, `halfvec(1024)`), scoped strictly by `patient_id` and active `consent_id`. Because per-patient corpora are small, retrieval uses exact hybrid search over the patient's own rows rather than a global ANN index.
3. **Guardrails & Safety Defenses:** Answers are sentence-buffered and released only after a verifier confirms every number and date appears in the cited sources; refusal templates cover medical advice, dosing, and cross-patient requests; untrusted document strings are fenced and screened for prompt injection ([AI Plan 05 TS-4](./docs/ai-ml/05-Trust-Safety-and-Security-ML.md#6-ts-4--prompt-injection-defence-t0)).

### 5.3 Web3 Cryptographic Trust & Verification
#### The On-Chain / Off-Chain Data Boundary

| Component | On-Chain Data | Off-Chain Data | Rationale |
|:---|:---:|:---:|:---|
| **Medical Report File** | ❌ No | Encrypted Object Storage | Storage costs, patient privacy, and DPDP right to erasure |
| **Patient Identification** | ❌ No | PostgreSQL (Encrypted) | Strict DPDP compliance |
| **Document Fingerprint** | `bytes32 commitment` | `salt` + original SHA-256 | Rainbow-table resistance & salted privacy |
| **Registrar Address & Block Time** | `address`, `uint64` | Mirrored in PostgreSQL | Immutable time-stamp proof independent of operator |
| **Issuer Identity (Lab/Doctor)** | Issuer Ethereum Address | Verified Institution Registry | Origin verification via digital signatures |
| **Consents & Permissions** | ❌ No | PostgreSQL Policy Layer | Dynamic revocation; on-chain permissioning is bypassable |
| **Audit Log Integrity** | Periodic Merkle Root | Append-only event rows | Detects operator tampering with historical access logs |

#### Smart Contract Reference Implementation
```solidity
pragma solidity ^0.8.24;

import "@openzeppelin/contracts/access/Ownable.sol";

/**
 * @title DocumentRegistry
 * @dev Anchors salted document commitments and audit Merkle roots for MediChain AI.
 */
contract DocumentRegistry is Ownable {
    struct Entry {
        address registrar;
        uint64 timestamp;
    }

    // Mapping: commitment => Entry (registrar, timestamp)
    mapping(bytes32 => Entry) public entries;
    
    // Mapping: authorized lab/doctor addresses
    mapping(address => bool) public issuers;

    event Registered(bytes32 indexed commitment, address indexed registrar, uint64 ts);
    event RootAnchored(bytes32 indexed root, uint64 ts);
    event IssuerStatusChanged(address indexed issuer, bool status);

    constructor() Ownable(msg.sender) {}

    function setIssuer(address issuer, bool status) external onlyOwner {
        issuers[issuer] = status;
        emit IssuerStatusChanged(issuer, status);
    }

    function register(bytes32 commitment) external {
        require(entries[commitment].timestamp == 0, "Document commitment already registered");
        require(commitment != bytes32(0), "Invalid null commitment");
        
        entries[commitment] = Entry(msg.sender, uint64(block.timestamp));
        emit Registered(commitment, msg.sender, uint64(block.timestamp));
    }

    function anchorRoot(bytes32 root) external onlyOwner {
        emit RootAnchored(root, uint64(block.timestamp));
    }

    function verify(bytes32 commitment) external view returns (bool exists, address registrar, uint64 timestamp) {
        Entry memory entry = entries[commitment];
        return (entry.timestamp != 0, entry.registrar, entry.timestamp);
    }
}
```

> [!WARNING]
> **Known gaps in this reference contract** (see [pros-and-cons §3.5](./docs/foundation/pros-and-cons.md#35-technical-inconsistencies-and-defects-p0p1) #4–6): `register()` does not check `issuers[msg.sender]`, so the issuer registry is not enforced; `anchorRoot()` only emits an event (roots are not stored); and registration is permissionless. Contract v2 adds `registerSigned(commitment, issuedAt, signature)` with EIP-712 issuer verification and stores audit roots. Until then the UI must not claim *origin* for unsigned documents — see the [trust ladder](./docs/ai-ml/05-Trust-Safety-and-Security-ML.md#2-trust-ladder-how-signals-combine-in-the-ui).

### 5.4 AI/ML Expansion Roadmap (34 capabilities)

Storage, extraction and summaries are commoditised (Aarogya Setu 2.0 ships Gemma 4–powered lab digitisation). The AI expansion therefore targets the three defensible promises — **authenticity, access transparency, clinician synthesis** — under ten binding rules (numbers from code, verified citations, PHI routing in code, signals not verdicts, eval before ship…).

| Area | Highlights | Plan |
|:---|:---|:---|
| **Document Intelligence v2** | On-device capture gate · pointer-based extraction (LLM cites table cells, never invents values) · crop re-read · calibrated confidence with a conformal ≤ 1% auto-accept error bound · LOINC mapping with an Indian lab-name lexicon · UCUM units · Rx parsing incl. `1-0-1` notation | [01](./docs/ai-ml/01-Document-Intelligence-v2.md) |
| **Longitudinal Intelligence** | **Reference Change Value** ("is this change real or noise?") · personal baselines · trend/change-point description · eGFR (CKD-EPI 2021), eAG · doctor-set test reminders | [02](./docs/ai-ml/02-Longitudinal-Biomarker-Intelligence.md) |
| **Clinician Copilot** | Pre-consult brief where every sentence is cited and numerically verified · since-last-visit diff · medication timeline · FHIR IPS export | [03](./docs/ai-ml/03-Clinician-Copilot-and-Pre-Consult-Brief.md) |
| **Patient Assistant** | Typed-tool RAG · reading-level glossary · terminology-locked Hindi translation · voice in/out · red-flag escalation · natural-language consent drafting | [04](./docs/ai-ml/04-Patient-Assistant-Multilingual-Voice.md) |
| **Trust & Safety ML** | Trust ladder · PDF/image forensics for unsigned uploads · issuer template fingerprints · audit-log anomaly detection · prompt-injection defence · Indian PHI de-identification | [05](./docs/ai-ml/05-Trust-Safety-and-Security-ML.md) |
| **Issuer & Lab Intelligence** | Pre-issuance QA · ML delta checks · assisted LIS→LOINC mapping · ABDM FHIR bundles | [07](./docs/ai-ml/07-Issuer-and-Lab-Intelligence.md) |
| **Platform** | Model gateway · `model_runs` provenance · 200+ report gold set · CI eval gates · bottom-up cost model · CDSCO MDSW / SAHI / BODH alignment | [06](./docs/ai-ml/06-MLOps-Evaluation-and-Governance.md) |

Every capability carries a **regulatory risk tier** (T0 operational → T3 predictive, out of scope). Start with the [AI/ML Strategy & Roadmap](./docs/ai-ml/00-AI-ML-Strategy-and-Roadmap.md).

---

## 6. Personas & End-to-End User Journeys

### 6.1 Core Personas

```mermaid
classDiagram
    class Patient {
        +UUID id
        +String ABHA_ID
        +String FullName
        +uploadDocument()
        +confirmExtraction()
        +grantConsent()
        +revokeConsent()
        +viewAccessLog()
    }
    class Doctor {
        +UUID id
        +String HPR_ID
        +String MedicalCouncilReg
        +viewPatientSummary()
        +verifyDocumentIntegrity()
        +issuePrescription()
    }
    class DiagnosticLab {
        +UUID id
        +String NABL_Accreditation_No
        +uploadReport()
        +signEIP712Report()
        +anchorCommitment()
    }
    class PlatformAdmin {
        +UUID id
        +verifyInstitution()
        +monitorAnomalies()
        +executeCryptoShred()
    }
```

### 6.2 Key Operational Workflows

#### Patient Document Ingestion & Verification
1. **Upload:** Asha uploads a 3-page lipid profile PDF.
2. **Local Digest & Stream:** Client generates SHA-256 hash. Backend receives stream, verifies digest, generates 32-byte cryptographically secure random salt, encrypts the file with AES-256-GCM, and persists ciphertext to Supabase Storage.
3. **Intelligent Ingestion:** Backend extracts parameters (Total Cholesterol, Triglycerides, HDL, LDL). The validation engine flags LDL (178 mg/dL) as elevated based on lab reference bounds.
4. **Human Confirmation:** Asha reviews the parameters on a split-screen viewer showing bounding boxes on the original PDF. She confirms the values.
5. **Blockchain Anchoring:** Confirmation triggers the backend relayer, which submits `register(keccak256(SHA256 || salt))` to Polygon Amoy.

#### Doctor Consultation & Tamper Verification
1. **Consent Invitation:** Asha shares her 6-month diabetic profile with Dr. Rao with a 48-hour auto-expiring access grant.
2. **Consult Review:** Dr. Rao logs in via OTP, views Asha's synthesized one-page delta sheet, and inspects historical HbA1c trajectory.
3. **Integrity Verification:** Dr. Rao clicks **Verify** on a specific report. Dr. Rao's browser:
   - Downloads the decrypted report bytes + salt over the authenticated API.
   - Computes `keccak256(SHA256(downloaded_file) || salt)` in Web Crypto.
   - Queries `DocumentRegistry.sol` directly on Polygon Amoy via a public RPC.
   - Confirms the timestamp and registrar address, rendering a green **Cryptographically Unaltered** badge.

#### Revocation & Access Log Audit
1. Asha navigates to **Access Management** and revokes Dr. Rao's permission.
2. Dr. Rao's subsequent HTTP requests instantly return `403 Forbidden`.
3. Asha reviews her **Activity Log**, displaying the exact UTC timestamps Dr. Rao opened each record, verified against the tamper-evident hash-chained log.

---

## 7. UI/UX Design Specification & Visual Identity

### 7.1 Clinical Design Philosophy
MediChain AI is styled as a **serious, trustworthy clinical instrument**, deliberately avoiding playful consumer-SaaS aesthetics. It uses warm paper and deep-ink bands, a serif for headings and clinical numbers, hairline rules instead of nested cards, one verdigris trust accent under 5% of the viewport, and plain language. Since DESIGN.md v1.4 the landing page and the patient app share **one visual system**. The full rationale (Hallmark anti-slop gates, the *Dose* and *Coral* materials) is in [Design-context.md](./docs/foundation/Design-context.md).

### 7.2 Design Tokens

> [!NOTE]
> **[DESIGN.md](./DESIGN.md) is the source of truth.** Values marked *v1.1* fix WCAG AA failures found in the [contrast audit](./docs/design/01-UI-Design-Systems-Research.md#8-accessibility-audit-of-current-tokens) and are **in code** (`frontend/src/app/globals.css`, as RGB channels so Tailwind opacity modifiers work). The full list, including the ink-band and paper-band extension, is in DESIGN.md.

```css
:root {
  /* Surfaces */
  --color-paper: #F6F4EE;            /* Warm morning-paper canvas */
  --color-surface: #FFFFFF;          /* Single-layer white sheets */
  --color-rule: #E5E7EB;             /* Decorative hairline dividers only */
  --color-rule-strong: #878E9B;      /* v1.1 — form-control borders (≥ 3:1) */

  /* Text */
  --color-ink: #111827;              /* Primary text (16.1:1 on paper) */
  --color-muted: #5F6673;            /* v1.1 — was #6B7280 (4.40:1 on paper, failed AA) */

  /* Trust & status accents (icon + text, never colour alone) */
  --color-verdigris: #1F7A6D;        /* Primary action, verified, in-range */
  --color-verdigris-hover: #186358;  /* Hover / text on sage tint */
  --color-sage: #DDE8E2;             /* Verified tint, normal-range band */
  --color-amber: #B45309;            /* Caution, needs review */
  --color-vermilion: #B91C1C;        /* v1.1 — was #DC2626 (4.39:1 on paper, failed AA) */

  /* Ink bands (masthead, receipt, footer) */
  --color-ink-950: #0B1416;          /* Black point of the duotone photography */

  /* Typography (next/font, app/fonts.ts): Source Serif 4 headings & numerals,
     IBM Plex Sans interface, IBM Plex Mono for dates and fingerprints. Text floor 13px. */
}
```

### 7.3 Signature UI Components
1. `<SealBadge level={0..4} issuer? />`: Trust-ladder status — *Verified from issuer* / *Unchanged since you added it* / *Edited before upload?* / *Being sealed* / *Doesn't match the sealed copy*. Replaces the single "Verified Authentic" badge, which over-claims origin for unsigned uploads.
2. `<RangeBar value={val} min={low} max={high} unit={unit} />`: A horizontal bounded spectrum placing patient readings inside or outside reference bands with clear numeric and text labels.
3. `<SourceCropViewer fileUrl={url} bbox={[x0,y0,x1,y1]} />`: Highlights the exact source region of the original PDF for an extracted biomarker or a cited sentence.
4. `<VerificationSequence />` — "The Seal": the single authored motion moment, driven by real hashing and chain-read events.

**Built today (prototype):** a range bar per result in the report sheet (`lib/range.ts`), the seal mark that draws on the latest result, a "Sealed" / "Not yet verified" state on every report, and a native-`<dialog>` report sheet and receipt drawer. The five-level SealBadge and the event-driven Seal are still planned.

### 7.4 Design System v2, Motion & AI Interaction Patterns

| Document | What it decides |
|:---|:---|
| [UI Design Systems Research](./docs/design/01-UI-Design-Systems-Research.md) | What we borrow from NHS, GOV.UK, UX4G (India), Carbon, Primer, Material 3 Expressive; what we reject (glass, spectacle components); DTCG 2025.10 tokens; motion library survey; contrast audit |
| [Design System v2 Plan](./docs/design/02-Design-System-v2-Implementation-Plan.md) | 11 audit findings (e.g. Inter never loaded, `shadow-xs` no-op in Tailwind 3.4); DTCG → Style Dictionary v5 → Tailwind v4 pipeline; shadcn/ui on Base UI; component inventory; i18n; CI quality gates |
| [Motion & Animated Components Plan](./docs/design/03-Motion-and-Animated-Components-Plan.md) | Motion tokens; "The Seal" storyboard; per-component motion specs; Motion (LazyMotion) + NumberFlow + Sonner; no fake progress timers; reduced-motion testing |
| [AI Interaction Patterns](./docs/design/04-AI-Interaction-Patterns.md) | Provenance lines, citation chips, verbal confidence, significance line, sentence-verified streaming, refusals, NHS-style urgency cards, anomaly alerts, consent drafting |
| [Frontend Audit Remediation Plan](./docs/design/05-Frontend-Audit-Remediation-Plan.md) | **Implemented.** 12 slices closing the 19 Nov 2026 Impeccable, design-taste and Ponytail audits: honest uploads, consent enforced on share, native dialogs, accessible chart, 13px floor, tests |
| [Motion Audit & Component Build Plan](./docs/design/06-Motion-Audit-and-Component-Build-Plan.md) | **Implemented.** CSS-only motion for the patient app (dialog, sheet, toast, tabs, chart draw, list inserts) and the landing page's timing fixes |

---

## 8. Database Schema & Data Models

The relational schema is maintained through **SQLAlchemy 2.0 Async Models** and migrated using **Alembic**.

```mermaid
erDiagram
    users ||--o{ patient_profiles : "extends (1:1)"
    users ||--o{ doctor_profiles : "extends (1:1)"
    users ||--o{ institutions : "affiliated with"
    users ||--o{ documents : "uploads / owns"
    users ||--o{ consents : "grants / receives"
    users ||--o{ access_events : "triggers"

    documents ||--o{ observations : "contains"
    documents ||--o| summaries : "has"
    documents ||--o{ chain_registrations : "anchored via"
    documents ||--o{ chunks : "tokenized into"
    documents ||--o{ document_signals : "forensic signals"
    observations ||--o{ observation_revisions : "revised by"
    model_runs ||--o{ observations : "produced"
    users ||--o{ briefs : "doctor reviews"

    consents ||--o{ consent_documents : "scopes"
    documents ||--o{ consent_documents : "governed by"

    users {
        uuid id PK
        string role "patient | doctor | lab | admin"
        string email UK
        string full_name
        string phone
        timestamptz created_at
    }

    documents {
        uuid id PK
        uuid patient_id FK
        uuid issuer_institution_id FK
        string category "lab | prescription | scan"
        string title
        date doc_date
        string storage_path
        bytea enc_dek
        bytea enc_iv
        bytea salt_enc
        bytea commitment
        string status "processing | confirmed | failed"
        timestamptz created_at
    }

    observations {
        uuid id PK
        uuid document_id FK
        uuid patient_id FK
        string analyte_code "LOINC mapping"
        string analyte_name
        float value_num
        string value_text
        string unit
        float ref_low
        float ref_high
        string flag "H | L | Normal"
        timestamptz observed_at "collection/report date"
        string method "HPLC | enzymatic | ..."
        float confidence "calibrated p_correct"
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
        string unit
        string reason "extracted | user_corrected | superseded"
        uuid actor_id
    }

    model_runs {
        uuid id PK
        string task
        string model
        string model_version
        string prompt_hash
        string data_class "synthetic | deidentified | phi"
        int latency_ms
        numeric cost_inr
    }

    consents {
        uuid id PK
        uuid patient_id FK
        uuid grantee_id FK
        string purpose
        timestamptz starts_at
        timestamptz expires_at
        timestamptz revoked_at
    }

    access_events {
        bigserial id PK
        timestamptz ts
        uuid actor_id FK
        uuid patient_id FK
        uuid document_id FK
        string action "read | verify | export"
        uuid consent_id FK
        bytea prev_hash
        bytea event_hash
    }

    chain_registrations {
        uuid id PK
        uuid document_id FK
        string network
        string contract_address
        string tx_hash
        bigint block_number
        timestamptz block_time
    }
```

> **v1.1 schema notes:** `observed_at` and `observation_revisions` close the gaps flagged in [pros-and-cons §3.5](./docs/foundation/pros-and-cons.md#35-technical-inconsistencies-and-defects-p0p1) (#2, #3); the observation index is `(patient_id, analyte_code, observed_at)`. Full DDL for AI-related tables (`analyte_catalog`, `lab_reference_ranges`, `extraction_candidates`, `document_signals`, `access_anomalies`, `briefs`, `care_plans`, `model_runs`) lives in the [AI/ML plans](./docs/ai-ml/00-AI-ML-Strategy-and-Roadmap.md#62-new--changed-data-entities-summary--full-ddl-in-each-plan).

---

## 9. REST API Specification

Base Path: `/api/v1`  
Authentication: `Authorization: Bearer <Supabase_JWT>`

| Method | Endpoint | Authorized Roles | Description |
|:---|:---|:---:|:---|
| `POST` | `/auth/session/exchange` | Any | Validates Supabase JWT, creates user profile, returns app claims |
| `GET` | `/me` | Any | Fetches current user profile and role details |
| `POST` | `/documents` | Patient, Lab | Multipart file upload (max 15MB). Encrypts file, creates processing record |
| `GET` | `/documents` | Patient | Lists patient documents with filters (`category`, `date`, `status`) |
| `GET` | `/documents/{id}` | Patient, Consented Doctor | Retrieves document metadata; writes to `access_events` |
| `GET` | `/documents/{id}/file` | Patient, Consented Doctor | Streams the exact original decrypted bytes (no content-encoding) for browser hashing |
| `GET` | `/documents/{id}/extraction`| Patient, Consented Doctor | Retrieves structured extracted parameters and AI summary |
| `PATCH`| `/observations/{id}` | Patient | Overrides/corrects extracted parameter; tracks original value in history |
| `POST` | `/documents/{id}/confirm` | Patient | Confirms extraction; triggers blockchain relayer registration |
| `GET` | `/documents/{id}/verification`| Patient, Consented Doctor | On-chain registration state, tx hash, block timestamp, and the salt in the JSON body (v1.1: moved out of the loggable `X-Doc-Salt` header) |
| `GET` | `/analytics/series` | Patient, Consented Doctor | Query param: `?analyte=LOINC&from=date&to=date` → longitudinal time-series |
| `GET` | `/analytics/compare` | Patient, Consented Doctor | Query param: `?doc_a=id&doc_b=id` → side-by-side delta table |
| `POST` | `/assistant/query` | Patient, Consented Doctor | RAG assistant endpoint; answers questions citing verified records |
| `POST` | `/consents` | Patient | Grants doctor access to specific documents with defined expiry |
| `DELETE`| `/consents/{id}` | Patient | Immediately revokes an active consent grant |
| `GET` | `/consents` | Patient, Doctor | Lists active and expired consents |
| `GET` | `/access-log` | Patient | Returns patient's chronological, plain-language audit timeline |
| `GET` | `/doctor/patients` | Doctor | Lists all patients with active, unexpired consents |
| `GET` | `/doctor/patients/{id}/summary`| Doctor | Generates 1-page clinician longitudinal trend summary (JSON / PDF) |

#### Planned AI/ML endpoints (v1.1)

| Method | Endpoint | Roles | Description | Plan |
|:---|:---|:---:|:---|:---:|
| `GET` | `/documents/{id}/events` | Patient, Lab | Server-Sent Events of real pipeline stages (replaces simulated progress) | [01](./docs/ai-ml/01-Document-Intelligence-v2.md#5-api-changes) |
| `POST` | `/documents/{id}/candidates/{cid}/resolve` | Patient | Accept / correct / reject an extracted value | [01](./docs/ai-ml/01-Document-Intelligence-v2.md#5-api-changes) |
| `GET` | `/documents/{id}/signals` | Patient, Consented Doctor | Forensic signals and trust-ladder level | [05](./docs/ai-ml/05-Trust-Safety-and-Security-ML.md#9-api) |
| `GET` | `/analytics/significance` | Patient, Consented Doctor | Reference Change Value verdict between two results | [02](./docs/ai-ml/02-Longitudinal-Biomarker-Intelligence.md#3-api-changes) |
| `GET` | `/analytics/trend` · `/analytics/derived` | Patient / Doctor | Descriptive trend; derived metrics (clinician-only) | [02](./docs/ai-ml/02-Longitudinal-Biomarker-Intelligence.md#3-api-changes) |
| `GET` | `/doctor/patients/{id}/brief` | Doctor | Verified, cited pre-consult brief (+ `.pdf`) | [03](./docs/ai-ml/03-Clinician-Copilot-and-Pre-Consult-Brief.md#7-api--data) |
| `POST` | `/assistant/query` (v2, SSE) | Patient, Consented Doctor | Typed-tool assistant with sentence-level verification | [04](./docs/ai-ml/04-Patient-Assistant-Multilingual-Voice.md#9-api) |
| `GET` | `/documents/{id}/summary?lang=hi` | Patient | Translated, reading-level-adapted summary | [04](./docs/ai-ml/04-Patient-Assistant-Multilingual-Voice.md#9-api) |
| `POST` | `/consents/draft` | Patient | Natural-language consent draft (never auto-grants) | [04](./docs/ai-ml/04-Patient-Assistant-Multilingual-Voice.md#9-api) |
| `GET` | `/access-log/alerts` | Patient | Access anomaly alerts | [05](./docs/ai-ml/05-Trust-Safety-and-Security-ML.md#9-api) |
| `POST` | `/lab/drafts/{id}/issue` | Lab | Pre-issuance QA, sign and register | [07](./docs/ai-ml/07-Issuer-and-Lab-Intelligence.md#5-api) |

---

## 10. Security, Privacy & Regulatory Compliance (DPDP & ABDM)

### 10.1 India Digital Personal Data Protection (DPDP) Act Compliance
- **Rule 4 Consent Manager Ready:** Consents are modeled as distinct, portable, revocable artifacts with explicit purpose specifications.
- **Rule 6 Security Safeguards:** End-to-end envelope encryption, strict role-based access control, and comprehensive activity logging.
- **Mandatory 1-Year Log Retention:** All audit records in `access_events` are maintained for at least 365 days.
- **72-Hour Breach Notification Protocol:** Incident response runbook detailing notification to the Data Protection Board of India and affected data principals.
- **Crypto-Shredding Right to Erasure:** Upon verified patient deletion requests, the file ciphertext, salt, and patient KEK are permanently purged, rendering on-chain salted commitments cryptographically unrecoverable.

### 10.2 Cryptographic Key Management & Storage Architecture
```
[Patient Record Ingestion]
       │
       ▼
Generate random 256-bit DEK
       │
       ├─► AES-256-GCM Encrypt(Raw File) ──► Ciphertext ──► Private Bucket
       │
       └─► AES-KeyWrap(Master KEK, DEK)  ──► enc_dek   ──► PostgreSQL Record
```

---

## 11. Architectural Decision Records (ADRs)

### ADR-01: Drop Prisma in Favor of Pure SQLAlchemy 2.0 Async
- **Context:** Initial prototypes considered using Prisma in Next.js and SQLAlchemy in FastAPI.
- **Decision:** Standardize exclusively on SQLAlchemy 2.0 Async and Alembic migrations.
- **Rationale:** Dual ORMs accessing the same PostgreSQL database cause schema drift, duplicate definitions, and bypass the central FastAPI policy authorization layer.

### ADR-02: Off-Chain Policy Enforcement vs On-Chain Access Control
- **Context:** Early Web3 health architectures attempted to store permissions on-chain via smart contracts.
- **Decision:** Execute all authorization checks off-chain in FastAPI, anchoring only document commitments and audit Merkle roots on-chain.
- **Rationale:** The backend controls file decryption keys, making on-chain permission checks redundant. Storing patient identifiers on-chain also directly violates DPDP right-to-erasure requirements.

### ADR-03: Zero Real Patient Health Information Sent to Free-Tier Hosted LLMs
- **Context:** Free-tier LLM endpoints reserve rights to utilize prompt payloads for model training.
- **Decision:** Restrict free hosted LLM APIs exclusively to synthetic test data during hackathon phases.
- **Rationale:** Transmitting real patient records to public free APIs violates basic medical confidentiality and Indian DPDP mandates.
- **Enforcement (v1.1):** a model gateway tags every call with a `data_class` and refuses `phi` to non-approved providers; production refuses to boot with a free-tier provider configured ([AI Plan 06 §2](./docs/ai-ml/06-MLOps-Evaluation-and-Governance.md#2-model-gateway)).

### ADR-04: Numbers From Code, Words From Models
- **Context:** Summaries, briefs and assistant answers contain values, deltas and derived metrics.
- **Decision:** All numbers are computed by deterministic, unit-tested functions; LLMs only phrase supplied facts, and a verifier rejects any sentence whose numbers or dates are not contained in its cited sources.
- **Rationale:** LLM arithmetic and unit handling are unreliable; a wrong number in health content is a safety incident.

### ADR-05: Typed Tools Instead of LLM-Generated SQL
- **Context:** The original RAG design described an "SQL engine" without specifying who writes the SQL.
- **Decision:** Assistants call a fixed catalogue of typed, parameterised, policy-checked functions; scope is resolved server-side before the model runs.
- **Rationale:** Free-form SQL from a model is an injection and authorisation risk ([pros-and-cons #14](./docs/foundation/pros-and-cons.md#35-technical-inconsistencies-and-defects-p0p1)).

### ADR-06: Trust Ladder Instead of a Single "Verified" Badge
- **Context:** A hash anchor proves integrity since registration, not origin.
- **Decision:** Five-level SealBadge (issuer-signed → unchanged since added → edited-before-upload signals → pending → mismatch).
- **Rationale:** Prevents over-claiming authenticity for unsigned uploads (PRD risk "users accept hash-only as authenticity").

### ADR-07: DTCG Tokens + Tailwind v4 as the Single Design Source
- **Context:** Token values had drifted between README, Tech Spec, DESIGN.md and CSS.
- **Decision:** Author tokens in W3C DTCG 2025.10 JSON, generate CSS/Tailwind/TS/DESIGN.md tables with Style Dictionary v5.
- **Rationale:** One source, CI-checked contrast, no drift ([Design Plan 02](./docs/design/02-Design-System-v2-Implementation-Plan.md)).

### ADR-08: CSS-First Motion With Motion (LazyMotion) for Presence; No Spectacle Libraries
- **Context:** Animated component collections are popular but mostly decorative.
- **Decision:** CSS transitions by default; Motion for React (LazyMotion) for presence/layout/springs on the landing page; one authored focal moment ("The Seal"); no GSAP/Lottie in the app. *Amended 19 Nov 2026:* the patient app's motion is CSS only (native `<dialog>` + `@starting-style`), and NumberFlow is dropped because clinical values swap instantly ([Design Plan 06 §5](./docs/design/06-Motion-Audit-and-Component-Build-Plan.md#5-deliberate-departures-from-plan-03)).
- **Rationale:** Calm clinical tone, ≤ 15 KB motion budget, honest event-driven feedback ([Design Plan 03](./docs/design/03-Motion-and-Animated-Components-Plan.md)).

---

## 12. Repository & Project Directory Structure

### 12.1 What exists today

```
medichain/
├── README.md                         # This file
├── AGENTS.md                         # Rules for AI coding agents (read first)
├── DESIGN.md                         # Design source of truth (tokens, type, gates), v1.4
├── PRODUCT.md                        # Product brief for design tooling (read by Impeccable)
├── handoff.md                        # State of the work at the end of the last session
├── docs/
│   ├── README.md                     # Documentation map & changelog
│   ├── foundation/                   # Deep analysis, PRD, Tech Spec, Implementation Plans,
│   │                                 #   pros-and-cons critique, Design-context
│   ├── ai-ml/                        # AI/ML strategy + 7 implementation plans
│   ├── design/                       # Design research; system, motion, AI UX plans;
│   │                                 #   05 audit remediation & 06 motion (implemented)
│   └── reference/                    # Original 44-page blueprint (PDF)
├── backend/                          # FastAPI API: auth, users, documents, consent, audit, chain (see backend/README.md)
├── contracts/                        # DocumentRegistry.sol + compiled ABI/bytecode JSON
├── frontend/                         # Next.js 15.5 prototype (synthetic data)
│   ├── src/app/
│   │   ├── (marketing)/              # / — landing page; marketing.css is the shared editorial layer
│   │   ├── dashboard/                # /dashboard — patient vault (its layout reuses marketing.css)
│   │   ├── fonts.ts                  # Source Serif 4, IBM Plex Sans & Mono (both surfaces)
│   │   └── globals.css               # Colour channels, motion tokens, CSS motion components
│   ├── src/components/               # Dashboard components; marketing/ for the landing page
│   ├── src/lib/                      # trend, range, consent, specimen, sha256, motion (+ tests)
│   ├── src/data/mockData.ts          # Synthetic patient (Asha Sharma)
│   ├── src/assets/marketing/         # Duotone photographs + CREDITS.md
│   ├── src/test/                     # Vitest setup and axe helper
│   ├── vitest.config.mts · tailwind.config.ts · next.config.ts
│   └── package.json · pnpm-lock.yaml · package-lock.json
├── .impeccable/                      # Design surface briefs & critiques
├── .agents/skills/impeccable/        # Design skill used by the edit hook
└── .codex/hooks.json                 # Impeccable PostToolUse / Stop hooks
```

### 12.2 Target structure (planned)

```
medichain/
├── .github/
│   └── workflows/
│       ├── backend-ci.yml           # Python lint, typecheck, pytest
│       ├── frontend-ci.yml          # Next.js build, eslint, vitest
│       └── contracts-ci.yml         # Hardhat compile, test, gas report
├── backend/
│   ├── app/
│   │   ├── main.py                  # FastAPI factory & middleware
│   │   ├── core/
│   │   │   ├── config.py            # Environment settings
│   │   │   ├── security.py          # JWT verification & RBAC
│   │   │   ├── crypto.py            # AES-256-GCM envelope encryption
│   │   │   ├── policy.py            # Central can_read / can_write gate
│   │   │   └── logging.py           # Structured logger (No-PHI)
│   │   ├── db/
│   │   │   ├── session.py           # Async SQLAlchemy engine
│   │   │   ├── models/              # SQLAlchemy model definitions
│   │   │   └── alembic/             # Database migrations
│   │   ├── modules/
│   │   │   ├── auth/                # Session exchange router & service
│   │   │   ├── documents/           # Upload, list, metadata endpoints
│   │   │   ├── extraction/          # OCR, LLM schema parser, validation
│   │   │   ├── analytics/           # Trend series & comparison endpoints
│   │   │   ├── consent/             # Grant, revoke, and audit router
│   │   │   ├── chain/               # Relayer service & contract client
│   │   │   └── assistant/           # Grounded RAG query router
│   │   ├── ai/                      # Gateway, pipelines, typed tools, calc, guards, eval (docs/ai-ml)
│   │   └── workers/
│   │       ├── extract_worker.py    # Background extraction processing
│   │       └── anchor_worker.py     # Background blockchain relayer
│   ├── tests/
│   │   ├── unit/                    # Crypto, policy, & validation tests
│   │   ├── api/                     # Consent matrix endpoint test suite
│   │   └── eval/                    # 50-report gold set accuracy eval
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── app/
│   │   ├── (auth)/                  # Login and onboarding screens
│   │   ├── (patient)/               # Vault, analytics, and sharing screens
│   │   ├── (doctor)/                # Clinician dashboard and review views
│   │   └── (verify)/                # Standalone public document verifier
│   ├── components/
│   │   ├── ui/                      # shadcn/ui base primitives
│   │   ├── seal/                    # SealBadge status stamps
│   │   ├── charts/                  # Recharts longitudinal trends
│   │   └── viewer/                  # PDF canvas & bounding box crops
│   ├── lib/
│   │   ├── api/                     # Generated OpenAPI TypeScript client
│   │   ├── crypto/                  # Browser Web Crypto SHA-256
│   │   └── web3/                    # viem public client for contract reads
│   ├── package.json
│   └── tailwind.config.ts
├── contracts/
│   ├── contracts/
│   │   └── DocumentRegistry.sol     # Anchoring smart contract
│   ├── scripts/
│   │   └── deploy.ts                # Polygon Amoy deployment script
│   ├── test/
│   │   └── DocumentRegistry.test.ts # Hardhat contract test suite
│   └── hardhat.config.ts
├── docs/                            # Documentation map, ai-ml/ and design/ plans
├── .env.example
├── AGENTS.md                        # AI coding agent prompt guidelines
└── README.md
```

> The planned `frontend/` layout uses route groups (`(patient)`, `(doctor)`, `(verify)`) and `components/{ui,domain}`; the current prototype will migrate during [Design System v2](./docs/design/02-Design-System-v2-Implementation-Plan.md).

---

## 13. Getting Started & Local Development Setup

### 13.0 Run the prototype today

The dashboard runs two ways. On its own, it uses synthetic mock data: no backend, keys or wallet needed. With the local backend, it shows the API's record: real uploads, extraction, consent, the access log and on-chain receipts, all on synthetic data.

> [!IMPORTANT]
> Run every command from `frontend/`. The repository root has **no `package.json`**: `npm run dev` there fails with `ENOENT`, and `npm install` there only creates a stray, empty `package-lock.json`.

```bash
cd frontend
npm install          # or: pnpm install (both lockfiles are kept in sync)
npm run dev          # http://localhost:3000 and http://localhost:3000/dashboard
npm test             # Vitest: 65 tests (logic, API mapping, components, axe-core)
npm run build        # production build
```

- **Landing page** (`/`): the tamper test hashes the report in your browser for real.
- **Patient dashboard** (`/dashboard`): HbA1c trend, reports, upload, report sheet, the original file, receipt and doctor access.

**Local walkthrough with the API** (no Supabase or testnet; see [backend/README](./backend/README.md#local-demo-no-supabase-no-testnet)):

```bash
# backend/.env: DEV_LOGIN=true, CHAIN_RPC_URL=memory, any SUPABASE_JWT_SECRET, a generated MASTER_KEK
cd backend && uv run alembic upgrade head && uv run uvicorn app.main:app --port 8000
cd backend && uv run python scripts/seed_demo.py          # once, in a second terminal
# frontend/.env.local: NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1
cd frontend && npm run dev                                # http://localhost:3000/dashboard
```

The dashboard signs in as the demo patient, Asha. Uploads go to the API, granting and stopping Dr. Rao's access changes real consents, and receipts come from the local chain. Opening an unsealed report lists its values to check against the original: fix any misread, then confirm to seal it. Dr. Rao's view is at http://localhost:3000/doctor: the patients who shared with her, a one-page summary where every value opens its source report at the cited page, and the shared reports. Not built yet: sign-in, compare and the assistant.

Sections 13.1–13.5 describe the planned full stack.

### 13.1 Prerequisites
- **Node.js:** v20.x or higher (22 recommended), with npm or pnpm
- **Python:** v3.12 or higher
- **PostgreSQL:** Local instance or free Supabase cloud instance
- **Polygon Amoy Testnet RPC & Funded Relayer Wallet** (via Alchemy Faucet)

### 13.2 Environment Setup
Create a root `.env` file referencing `.env.example`:

```bash
# Supabase Configuration
SUPABASE_URL="https://your-project.supabase.co"
SUPABASE_ANON_KEY="your-anon-key"
SUPABASE_SERVICE_ROLE_KEY="your-service-role-key"
DATABASE_URL="postgresql+asyncpg://postgres:password@localhost:5432/medichain"

# Application Encryption Key (32-byte Base64 string for dev)
MASTER_KEK="U2VjcmV0S2V5Rm9yRGV2RW52ZWxvcGVFbmNyeXB0aW9uMTIzNA=="

# AI Service Keys
GEMINI_API_KEY="your-google-ai-studio-key"

# Blockchain Configuration (Polygon Amoy)
POLYGON_AMOY_RPC_URL="https://polygon-amoy.g.alchemy.com/v2/your-alchemy-key"
RELAYER_PRIVATE_KEY="0x_your_funded_testnet_private_key"
DOCUMENT_REGISTRY_ADDRESS="0x_deployed_contract_address"
```

### 13.3 Backend Setup
```bash
cd backend
python -m venv venv
# On Windows:
.\venv\Scripts\activate
# On Linux/macOS:
source venv/bin/activate

pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

### 13.4 Frontend Setup
See [§13.0](#130-run-the-prototype-today). The planned route groups and components are in [§12.2](#122-target-structure-planned).

### 13.5 Smart Contract Deployment
```bash
cd contracts
pnpm install
npx hardhat test
npx hardhat run scripts/deploy.ts --network amoy
```

---

## 14. Testing & Verification Strategy

```mermaid
flowchart TD
    subgraph TESTS["Testing Pyramid"]
        E2E["Playwright E2E\n(Full Ingestion & Tamper Demo)"]
        GOLD["50-Report Gold Set Eval\n(Analyte-Level Accuracy Checks)"]
        API_TEST["Consent Matrix API Tests\n(Every Role × Every Endpoint)"]
        UNIT["Unit Tests\n(AES-GCM, Policy Engine, Smart Contract)"]
    end
    UNIT --> API_TEST --> GOLD --> E2E
```

### 14.0 AI & Design Quality Gates (v1.1)

| Gate | Threshold | Defined in |
|:---|:---|:---|
| Extraction gold set (≥ 200 reports, stratified) | No metric drop > 1 pt; auto-accepted error upper bound ≤ 1% | [AI Plan 01 §7](./docs/ai-ml/01-Document-Intelligence-v2.md#7-evaluation-plan) |
| Brief/answer verifier seeded-error suite | 100% rejection | [AI Plan 03 §2.3](./docs/ai-ml/03-Clinician-Copilot-and-Pre-Consult-Brief.md#23-verifier-the-safety-core) |
| Red-team suite (injection, advice, cross-patient) | 100% pass | [AI Plan 06 §5](./docs/ai-ml/06-MLOps-Evaluation-and-Governance.md#5-red-teaming-programme) |
| Token contrast | All text pairs ≥ 4.5:1; control borders ≥ 3:1 | [Design Plan 02 §8](./docs/design/02-Design-System-v2-Implementation-Plan.md#8-quality-gates--testing) |
| axe-core + reduced-motion snapshots | Zero serious violations | [Design Plan 03 §8](./docs/design/03-Motion-and-Animated-Components-Plan.md#8-performance--testing) |

### 14.1 Key Test Commands
- **Frontend unit, component and accessibility tests (exist today):**
  ```bash
  cd frontend && npm test
  ```
  Covers the tamper-demo hash contract, trend and range arithmetic, consent transitions, upload validation, the report list, report sheet and chart, with axe-core checks.
- **Backend Unit & Consent Matrix Tests** *(planned)*:
  ```bash
  cd backend && pytest -v tests/
  ```
- **Smart Contract Hardhat Tests** *(planned)*:
  ```bash
  cd contracts && npx hardhat test
  ```
- **End-to-End Browser Tamper Test** *(planned)*:
  ```bash
  cd frontend && pnpm test:e2e
  ```

---

## 15. Implementation Roadmaps

### Roadmap A: 36-Hour Hackathon MVP

| Timeframe | Workstream | Key Deliverables |
|:---:|:---|:---|
| **Hours 0–2** | Environment & Scaffolding | Monorepo setup, Supabase link, design token integration |
| **Hours 2–6** | Foundation & Auth | Supabase Auth exchange, SQLAlchemy models, baseline migrations |
| **Hours 6–10** | Ingestion & Crypto | AES-256-GCM module, encrypted upload to private storage |
| **Hours 10–16** | AI Extraction Engine | Dual-mode parser, JSON schema structuring, split-screen confirm UI |
| **Hours 16–20** | Longitudinal Trends | Biomarker delta calculations, Recharts trend charts, summary card |
| **Hours 20–24** | Smart Contract & Anchor | Deploy `DocumentRegistry.sol` to Amoy, relayer integration, viem verifier |
| **Hours 24–28** | Access Control & Auditing | Consent grant/revoke endpoints, hash-chained audit timeline |
| **Hours 28–30** | Doctor Synthesis View | One-page clinician dashboard, source-linked report navigation |
| **Hours 30–32** | Grounded Q&A Assistant | Policy-scoped RAG assistant handling 3 core clinical question archetypes |
| **Hours 32–34** | Polish & Tamper Test | Pre-loading synthetic demo data, rehearsing live file-tamper test |
| **Hours 34–36** | Dry Run & Backup Video | 3 consecutive demo rehearsals, backup walkthrough recording |

### Roadmap B: 9–15 Month Production Roadmap

```mermaid
gantt
    title MediChain AI Full Production Roadmap
    dateFormat  YYYY-MM-DD
    section Foundation & Security
    Hardened Architecture & KMS          :2026-11-15, 30d
    DPDP & Security Audit (VAPT)         :2026-12-15, 45d
    section Core Clinical Platforms
    Doctor & Lab Portals                 :2027-01-15, 60d
    EIP-712 Signed Issuance              :2027-02-15, 45d
    section National Interoperability
    ABDM M1 & M3 Integration            :2027-03-15, 90d
    section Scaling & Mobile
    React Native Mobile Apps             :2027-05-15, 60d
    Production Mainnet Anchoring         :2027-06-15, 30d
```

### Roadmap C: AI/ML & Design System Tracks

Two tracks run alongside Roadmap B. Each has its own stage gates.

| Track | Hackathon+ (synthetic data) | Beta | Vision | Plans |
|:---|:---|:---|:---|:---|
| **AI/ML** | Model gateway skeleton · PDF forensic signals · Reference Change Value · cited brief v0 · Hindi summary · document classifier | Gold set 200+ & CI eval · self-hosted inference · extraction hardening · de-identification · audit anomalies · assistant v2 · lab pre-issuance QA · derived metrics | Medication timeline · voice · issuer template fingerprints · ML delta checks | [AI Strategy §8](./docs/ai-ml/00-AI-ML-Strategy-and-Roadmap.md#8-phased-roadmap) |
| **Design system** | ✅ Contrast token fixes · ✅ fonts via `next/font` · ✅ fake timers removed (uploads added unverified) · ✅ one visual system for both surfaces · SealBadge v2 trust ladder | DTCG tokens + Tailwind v4 · shadcn/ui primitives · The Seal motion · i18n (`hi`) · Storybook + axe + visual regression | Dim/evening theme · React Native token consumption | [Design Plan 02 §9](./docs/design/02-Design-System-v2-Implementation-Plan.md#9-work-breakdown) · [Design Plan 03 §9](./docs/design/03-Motion-and-Animated-Components-Plan.md#9-work-breakdown) |

**AI stage gates:** G1 → beta (PHI routing proven, gold set ≥ 200) · G2 → clinician-support features live (clinical advisor sign-off, CDSCO MDSW classification opinion) · G3 → real PHI in assistant · G4 → lab features (design-partner LOI). Details in [AI Strategy §8.1](./docs/ai-ml/00-AI-ML-Strategy-and-Roadmap.md#81-stage-gates).

---

## 16. Cost Analysis & Infrastructure Economics

| Operational Stage | Monthly Cost (INR) | Monthly Cost (USD) | Primary Cost Drivers |
|:---|:---:|:---:|:---|
| **Hackathon Prototype** | ₹0 – ₹100 | \$0 – \$1 | Free-tier Supabase, Render, Vercel, Amoy Faucets |
| **Private Beta (100–500 users)** | ₹5,200 – ₹10,500 | \$57 – \$117 | Supabase Pro (\$25), Always-on API (\$7), Paid Flash API |
| **Commercial Scale (50k MAU)** | ₹2.5L – ₹7.5L | \$2,800 – \$8,300 | HA Managed Postgres, KMS HSM, Private GPU, VAPT & DPO |

> These are top-down estimates. The AI line is being replaced by a **bottom-up per-report model** (GPU-seconds × cost, cache hit rates, idle-GPU overhead) in [AI Plan 06 §8](./docs/ai-ml/06-MLOps-Evaluation-and-Governance.md#8-bottom-up-cost-model): illustratively ≈ ₹0.27 of GPU compute per report, with idle GPU capacity — not per-report compute — dominating beta costs. Numbers will be replaced with benchmark results.

---

## 17. Guidelines for AI Coding Agents (AGENTS.md)

The full rules live in **[AGENTS.md](./AGENTS.md)**. In summary, when collaborating on this repository using automated AI coding agents:
1. **Vertical Slices Only:** Implement one functional slice at a time (e.g., *Model + Migration + Endpoint + Unit Test*). Never request full application builds in a single prompt.
2. **Never Bypass Policy:** Never query documents or observations directly without routing through `policy.py:can_read()`.
3. **Keep Smart Contracts Minimal:** Do not add complex business logic or storage mappings to `DocumentRegistry.sol`. Keep contract code under 60 lines.
4. **Preserve Documentation Integrity:** Retain all existing code comments, docstrings, and architectural tags (`[FACT]`, `[ASSUMPTION]`, `[VERIFY]`).
5. **Follow the AI rules R1–R10:** numbers from code, verified citations, `data_class` PHI routing, typed tools only, signals not verdicts, eval before ship.
6. **Follow DESIGN.md gates:** semantic tokens only, one primary action, no spectacle motion, no fake progress timers.

---

## 18. Disclaimers & Source Notes

- **Not Medical Advice:** MediChain AI is an informational and document verification platform. It does not provide medical advice, diagnosis, or treatment.
- **Not Legal Counsel:** Regulatory interpretations of the Digital Personal Data Protection (DPDP) Act, 2025/2026 Rules, and ABDM sandbox requirements are technical planning summaries. Consult qualified Indian healthcare data counsel prior to production launch.
- **Not a Regulatory Opinion on AI:** Risk tiers and CDSCO Medical Device Software / SAHI / BODH notes in the AI/ML plans are planning aids, not classification opinions.
- **Reference Blueprint:** Sourced from [MediChain_AI_Blueprint.pdf](./docs/reference/MediChain_AI_Blueprint.pdf) (v1.0, 7 November 2026).
- **Research Currency:** Model, library and regulatory facts in `docs/` were researched on 18 November 2026; items tagged `[VERIFY]` must be re-checked before adoption.

---

## 19. Documentation Map

| Need | Document |
|:---|:---|
| Reading order & full catalogue | [docs/README.md](./docs/README.md) |
| Product requirements | [02-PRD.md](./docs/foundation/02-PRD.md) |
| Technical specification | [03-Tech-Spec.md](./docs/foundation/03-Tech-Spec.md) |
| Build plans (hackathon + production) | [04-Implementation-Plans.md](./docs/foundation/04-Implementation-Plans.md) |
| AI/ML strategy & 7 implementation plans | [docs/ai-ml/](./docs/ai-ml/00-AI-ML-Strategy-and-Roadmap.md) |
| Design research, design system v2, motion, AI UX | [docs/design/](./docs/design/01-UI-Design-Systems-Research.md) |
| Frontend audit remediation & motion build (implemented) | [Design Plan 05](./docs/design/05-Frontend-Audit-Remediation-Plan.md) · [Design Plan 06](./docs/design/06-Motion-Audit-and-Component-Build-Plan.md) |
| Blueprint analysis | [docs/foundation/01-Deep-Analysis.md](./docs/foundation/01-Deep-Analysis.md) |
| Original blueprint | [docs/reference/MediChain_AI_Blueprint.pdf](./docs/reference/MediChain_AI_Blueprint.pdf) |
| State of the work, for the next agent | [handoff.md](./handoff.md) |
| Design tokens & gates (source of truth) | [DESIGN.md](./DESIGN.md) |
| Critique & gap list | [pros-and-cons.md](./docs/foundation/pros-and-cons.md) |
| Rules for AI coding agents | [AGENTS.md](./AGENTS.md) |

---

*Built with precision for India's digital healthcare transformation.*
