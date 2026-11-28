# MediChain documentation

| File | Answers |
|:---|:---|
| [STATUS.md](./STATUS.md) | **Start here.** In plain English: what works today, what isn't built yet, suggested order, known problems, decisions waiting on the owner |
| [TECHNICAL.md](./TECHNICAL.md) | How the code works today: architecture, security, data model, API, extraction, blockchain, frontend, configuration, tests, gotchas |
| [ROADMAP.md](./ROADMAP.md) | Why MediChain exists, the rules every feature follows (AI rules R1–R10, risk tiers, UI rules), and everything left to build, in order |
| [reference/](./reference/) | The original 44-page blueprint (PDF) and the DNA-helix design handoff; archived sources |

Binding rules for changing code are in [AGENTS.md](../AGENTS.md); design tokens and UI gates are in [DESIGN.md](../DESIGN.md).

## Conventions

- **Tags:** `[VERIFY]` means re-check against a primary source before relying on it; `[ASSUMPTION]` means a planning guess; `[ESTIMATE]` means a measured guess.
- **Links:** relative Markdown links only.
- **Dates:** "28 Nov 2026" style.
- **Keeping them current:** update the affected file in the same change as the code (AGENTS.md §2).

## History

On 28 Nov 2026 these three files replaced 24 earlier documents:
- the PRD, Tech Spec, implementation plans and blueprint analysis;
- the critique;
- 8 AI/ML plans and 6 design plans;
- the context snapshot, the plain-English guide and `handoff.md`.

Their full text, including database designs, prompts, task estimates and research sources, is in git history at commit `a3a83e4`:

```powershell
git show a3a83e4:docs/foundation/03-Tech-Spec.md
```

| Date | Change |
|:---|:---|
| 28 Nov 2026 | Consolidated all documentation into STATUS, TECHNICAL and ROADMAP; old documents removed |
| 28 Nov 2026 | Blockchain plan phases 1–2: Hardhat project, contract v2, RPC-budgeted chain client, local chain in `med`, CI |
| 21 Nov 2026 | Doctor's view; review and confirm values; dashboard on the local API |
| 20 Nov 2026 | Backend slices 1–9 and the local demo |
| 19 Nov 2026 | Frontend audit remediation and motion work; one visual system |
| 18 Nov 2026 | AI/ML and design plans added; landing page rebuilt |
| 8 Nov 2026 | First foundation documents from the blueprint |
