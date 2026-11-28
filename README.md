# MediChain AI

*Provably unaltered medical records, patient-controlled sharing, and clinician-ready trends.*

MediChain is a safe online folder for lab reports. It reads the numbers out of each report and charts them over time. Patients can share chosen reports with a doctor for a set number of days, and a tamper-evident log records every view. A small blockchain registry proves a report hasn't changed since it was sealed. Only salted fingerprints go on chain, never health data.

**Status (28 Nov 2026):** the whole journey works end to end as a local demo with synthetic patients. Real sign-in, hosting and the AI features are not built yet.

## Documentation

| Read | For |
|:---|:---|
| [docs/STATUS.md](./docs/STATUS.md) | **Start here.** Plain English: what is built, what is left, known problems, decisions waiting |
| [docs/TECHNICAL.md](./docs/TECHNICAL.md) | How the code works today: architecture, security, data model, API, blockchain, frontend, tests |
| [docs/ROADMAP.md](./docs/ROADMAP.md) | Why it exists, the rules every feature follows, and the full plan in order |
| [AGENTS.md](./AGENTS.md) | Binding rules for anyone, human or AI, changing the code |
| [DESIGN.md](./DESIGN.md) | Design tokens and UI gates (source of truth) |
| [PRODUCT.md](./PRODUCT.md) | Product brief read by the design tooling |
| [backend/README.md](./backend/README.md) | Running the API, every route, and backend internals |

## Run it

From the repository root on Windows:

```powershell
.\med.cmd
```

On macOS or Linux, run `python med.cmd`. It needs `uv`, Node.js and npm; the local Hardhat chain needs Node 22.13 or later.

`med` starts a local blockchain, the API, synthetic demo data and the website. Then open:
- `http://localhost:3000/dashboard` (the patient)
- `http://localhost:3000/doctor` (the doctor)
- `http://localhost:3000/` (the landing page)

To run parts separately and run the tests, see [TECHNICAL.md §10](./docs/TECHNICAL.md#10-running-testing-and-ci).

## Repository

| Path | What |
|:---|:---|
| `frontend/` | Next.js 15.5, React 19, Tailwind CSS 3.4 |
| `backend/` | FastAPI, SQLAlchemy 2 (async), Alembic, web3.py |
| `contracts/` | Hardhat 3 project: `DocumentRegistry.sol` v2 |
| `docs/` | The three documents above; `reference/` keeps the original blueprint PDF and a design handoff |
| `med.cmd` | One-command local demo |

## Disclaimers

- **Not medical advice.** MediChain is an informational and document-verification tool. It does not diagnose, prescribe or give dosing advice.
- **Not legal counsel.** Notes on India's DPDP Act, ABDM and CDSCO medical-device software rules are planning aids. Consult qualified counsel before any production launch.
- **Synthetic data only** until the gates in [ROADMAP.md §5.5](./docs/ROADMAP.md#55-ai-and-ml-planned-none-built) and the production work in §5.4 are complete.
- **Source:** the original research is [docs/reference/MediChain_AI_Blueprint.pdf](./docs/reference/MediChain_AI_Blueprint.pdf) (v1.0, 7 Nov 2026). The detailed plans condensed into `docs/` on 28 Nov 2026 remain in git history at commit `a3a83e4`.
