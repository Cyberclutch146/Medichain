# Handoff: Frontend Remediation & Motion Pass

> **Date:** 19 Nov 2026 · **For:** the next agent (Sonnet) picking this branch up
> **Branch:** `claude/ecstatic-lamport-fje8le` · **Base:** `c777106` (last pushed commit)
> **State:** all work below is **committed** on the branch in four commits on top of `c777106` (test harness → dashboard → landing → docs and repository tidy). **Not pushed**; no pull request. §5 below was the plan for that split.
> **Repository layout changed (19 Nov):** the foundation docs now live in `docs/foundation/` and the blueprint PDF in `docs/reference/`. Only README, AGENTS, DESIGN, PRODUCT and this file stay at the root. Every relative link was rewritten and checked (0 broken links or anchors).
> **Previous handoff** (18 Nov docs pass) is in git history: `git show 0d4901d:handoff.md`.

Read [AGENTS.md](./AGENTS.md) first; its rules are binding. Then read this file, then [Design Plan 05](./docs/design/05-Frontend-Audit-Remediation-Plan.md) and [Design Plan 06](./docs/design/06-Motion-Audit-and-Component-Build-Plan.md).

---

## 1. TL;DR

- Three audits were run on `frontend/` on 19 Nov:
  - **Impeccable** (technical design quality): 11/20.
  - **Design-taste lens** (marketing-site checklist).
  - **Ponytail** (correctness, safety, tests, lean code): 19 findings, 7 must-fix.
- Their findings were merged into two plans. Plan 05 has 12 slices; Plan 06 has motion components M0–M10.
- **Both plans are implemented** except Plan 05 **Slice 11** (show the real dashboard on the landing page). Slice 11 is blocked on decision **D-A**: one visual system or two.
- Current results:
  - `npm test`: **29 tests pass** (7 files).
  - `tsc --noEmit` is clean.
  - `next build` passes.
  - Key flows were verified in a browser at 375 px.
- **Your first job:** clear the leftovers in §6, then commit (see §5 for how to split the commits).

---

## 1d. Backend slices 1–4 (20 Nov, branch `claude/backend`)

`backend/` now exists: FastAPI + SQLAlchemy 2 async + Alembic, 47 pytest tests. Read [backend/README.md](./backend/README.md) first.

1. **Auth and users:**
   - Supabase token verification (HS256 secret or JWKS).
   - The role comes only from `app_metadata.role`.
   - `POST /auth/session/exchange`, `GET/PATCH /me`.
2. **Documents:**
   - AES-256-GCM per file, with the key wrapped by `MASTER_KEK`.
   - Type checked by magic bytes.
   - `core/policy.py` is the single gate.
   - `access_events` are hash-chained per patient.
   - No PHI in logs: SQLAlchemy `hide_parameters`, and the aiosqlite DEBUG log is silenced.
3. **Consent:**
   - grant (all reports, or a list, ≤ 90 days), revoke, and lists;
   - the access log with `chain_intact`;
   - the doctor's patient and document views.
4. **Chain:**
   - `contracts/DocumentRegistry.sol` (registrar-only `register`, stored roots).
   - `POST /documents/{id}/confirm` registers once; an outage leaves `registration_pending`.
   - `GET /documents/{id}/verification` returns the salt, commitment, transaction and a live contract read.
   - Tested on eth-tester and py-evm. `safe-pysha3` is overridden away because it needs a C compiler.

**Gotchas:**
- Tests use in-memory SQLite (`StaticPool`), so timestamps come back without a zone. Use `policy.aware()`.
- Make every commit conditional on `uv run pytest` passing, without piping it through `tail`. A failing test slipped through once that way.
- A long bash heredoc broke the shell tool. Write files with the Write tool.

5. **Extraction (slice 5):** rule-based reading of text PDFs into `observations`, with page, box, lab flag, `needs_review` (unexpected unit or implausible value), `PATCH /observations/{id}` keeping `observation_revisions`, and confirm blocked until everything is reviewed. Also fixed: `documents.status` was `VARCHAR(16)`, too short for `registration_pending` on Postgres, and pdfminer's DEBUG log leaked report text.
6. **Analytics (slice 6):** `GET /analytics/series` (one test's confirmed values over time; a doctor sees only shared reports via `policy.readable_scope`) and `GET /analytics/compare` (shared tests with exact decimal deltas). Both logged.
7. **Doctor summary (slice 7):** `GET /doctor/patients/{id}/summary`, deterministic facts per test (latest, previous, change, sources), lab-flagged first, consent-scoped and logged. No PDF export yet.
8. **Significance (slice 8):** `GET /analytics/significance`, Reference Change Value per AI Plan 02 LB-1 (symmetric, or log-normal above 10 % CV_I), with fixed patient and clinician wording. CVs are demo values marked `[VERIFY]` in `extraction.CATALOG`; lab comparability is unknown (`same_lab: null`) until labs are stored.
9. **Assistant, rules-only (slice 9):** `POST /assistant/query` (patients). Red flags, then refusal classes, then canned answers (latest value, change with RCV, "what changed since <month>") built from confirmed values with observation citations. No question text stored or logged. No LLM: the gateway, `model_runs` and gold set come first.
10. **Local demo:** `DEV_LOGIN=true` adds `POST /dev/token` for the demo patient and doctor (`app/dev.py`, fixed ids); `CHAIN_RPC_URL=memory` runs the registry on an in-process EVM, replayed at startup; `scripts/seed_demo.py` fills a running API with four synthetic reports and a consent. Both settings are refused unless the database is SQLite. The frontend still reads mock data and doesn't call the API.
11. **Dashboard on the API:** with `NEXT_PUBLIC_API_URL` set, `/dashboard` signs in as the demo patient (`lib/api.ts`) and shows the API's reports (confirmed values only), HbA1c series, receipts, original files, consents and access log; upload, grant, stop and share call the API. Unset, it stays on mock data. Consents now carry `grantee_name`; document timestamps are returned in UTC.
12. **Review and confirm:** an unsealed report opens on its values (`ReviewValues.tsx`): marked ones open a correction field with the API's reason, any can be fixed (`PATCH /observations/{id}` in the expected unit, which extraction now returns as `expected_unit`), and "Confirm and seal" stays disabled until nothing is marked. A pending chain shows a retry note.
13. **Doctor's view:** `/doctor` signs in as the demo doctor: patient list, access banner, a Summary tab (`TrendSheet.tsx`: latest value, lab flag, change, every value opening its source PDF at the cited page via `SourceDialog.tsx`) and a Reports tab. `Header` now takes its tabs and user name. Also fixed: concurrent appends forked the access-log hash chain on SQLite (only Postgres had a lock); `audit.record` now takes the SQLite write lock first (`tests/test_audit.py`). The original file is fetched once per document, not on every render.

**Not built yet:**
- model gateway and `model_runs`, OCR and model extraction, the cited narrative brief, the LLM assistant;
- background workers and registration retry (only a manual re-confirm);
- rate limiting, `Idempotency-Key`, lab issuance;
- frontend: sign-in, compare (patient and doctor), the assistant, significance lines on the doctor's sheet.
- The Supabase Storage path and the Amoy deployment are untested against real services.

## 1c. Privacy helix on the landing page (19 Nov, branch `claude/privacy-helix`)

- **Source:** a design handoff ("DNA strand landing page animation"), adapted rather than dropped in. The original element, its prompt and its thumbnail are archived in `docs/reference/design-handoffs/dna-helix/`. Its foreign "Classical" design system, preview page and runtime were not committed.
- **What shipped:**
  - `lib/helix.ts` holds pure geometry, with 6 tests, plus `mountHelix`.
  - `components/marketing/HelixBand.tsx` is a canvas plus one effect.
  - It sits in `PrivacyLedger` between the two columns, from `md` up.
- **Changes from the handoff:**
  - ghost geometry in MediChain colours, read from `--color-*-rgb`;
  - no scroll boost, hover label, invented base-pair data, uppercase kickers or caption;
  - two-pass drawing instead of a per-frame depth sort;
  - turns about 4 s on entering view, then rests (WCAG 2.2.2), and resumes on mouse hover;
  - no work off-screen;
  - a still frame under reduced motion;
  - pixel density capped at 1.5 under 768 px;
  - no blur where canvas `filter` is unsupported. `[VERIFY]` Safari's canvas filter support.
- **Measured:** about 0.2 ms of JavaScript per frame (32 strokes, 17 sprite draws). The browser pane drops frames equally for a trivial control animation, so a real-device recording is still owed.
- **Known, unrelated:** Next 15.5 warns that image `quality` values 70 and 72 aren't in `images.qualities`. This will be required in Next 16 and is a one-line `next.config.ts` change in its own slice.

## 1b. Later on 19 Nov: dashboard visual overhaul (supersedes parts of §2.1)

The owner found the dashboard generic, so it now uses the **landing page's editorial world** (Plan 05, D-A resolved as one system; DESIGN.md v1.4).

- **Shared layer:**
  - `app/fonts.ts` holds Source Serif 4, IBM Plex Sans and IBM Plex Mono, used by both layouts.
  - `app/dashboard/layout.tsx` wraps the app in `.mk` and imports `(marketing)/marketing.css`.
  - Inter is removed from `app/layout.tsx`.
- **Masthead (`Header.tsx`):**
  - An ink band with the duotone `closing-graduations.jpg` photograph, which settles once on load.
  - Tab nav with a sliding underline.
  - Each tab's headline is built from data. On Overview, a paper result slip shows the latest HbA1c, the change in points, and a seal that draws.
- **Overview:**
  - **Chart** (`HeroTrajectory.tsx`): the line draws with a **clip-path wipe**, and the latest point is a `SealMark` that seals. Don't go back to `stroke-dasharray`: it breaks on a stretched, non-scaling stroke.
  - **Reports ledger** (`ReportList.tsx`).
  - **Upload slip** (`ReportDropzone.tsx`, whose primary button is `mk-btn--dark`).
  - **`SharingStrip`**, with a days bar that drains on revoke and fills on grant.
- **Report sheet (`ReportDetailModal.tsx`):** a paper document with a **range bar** per value. Markers glide in. The logic is in `lib/range.ts`, which has tests.
- **Receipt drawer:** dark ink sheet, fingerprints grouped into blocks of 8, and a seal that draws on open.
- **Doctor access:** a sheet with an initials avatar, a days numeral and bar, "Stop sharing" with a confirm step, and a plain-language access log.
- **Data and copy:**
  - The seed log entries are rewritten without jargon.
  - The HbA1c range reads `< 7.0`.
  - HbA1c always shows one decimal place.
  - `formatDay` prints "4 Sep 2026" (en-US month names, day-first order; en-IN and en-GB give "Sept").
- **Checks:** 32 tests pass; build OK. The Impeccable detector on `/dashboard` reported only a widowed word, which is fixed. At 375 px there is no horizontal scroll and no text under 13 px.

---

## 2. What changed

### 2.1 Patient dashboard (`frontend/src/app/dashboard`, `frontend/src/components`)

| Area | Now | Files |
|:---|:---|:---|
| Clinical numbers | Computed from data: "Down 1.2 points since Oct 2025"; chart range derived from the values; HbA1c 7.4% is **High** (it was wrongly "Normal") | `lib/trend.ts`, `HeroTrajectory.tsx`, `data/mockData.ts` |
| Consent | Pure functions take `now`. Sharing is **refused** while access is revoked. Real expiry dates. Every grant, revoke and share is logged with a stable id | `lib/consent.ts`, `dashboard/page.tsx`, `DoctorAccessCard.tsx` |
| Uploads | Added immediately as **unverified**: no receipt, no biomarkers, no fake timers or spinner, no `Math.random` hashes. Type and size checked on drop | `ReportDropzone.tsx`, `ReportList.tsx`, `types/index.ts` (`receipt?` now optional) |
| Dialogs | Native `<dialog>` + `showModal()`: focus trap, inert page, Escape closes only the top layer, focus restored. The PDF-preview state resets on close | `ReportDetailModal.tsx`, `ReceiptDrawer.tsx` |
| Chart | SVG draws only the line and band (`aria-hidden`). Points are HTML `<button aria-pressed>` and labels are HTML text (13 px or more on phones; was about 5 px) | `HeroTrajectory.tsx` |
| Toasts | Always-mounted `role="status"` live region; 6 s, paused on hover, focus or hidden tab; has a dismiss button | `Toast.tsx` (new) |
| Header | Tabs on their own row on mobile, 44 px tall, `aria-current="page"`, sliding underline | `Header.tsx` |
| Search | "2 of 3 reports"; empty state with a Clear button | `ReportList.tsx`, `dashboard/page.tsx` |
| Receipt | `<dl>` rows and a copy button for each hash | `ReceiptDrawer.tsx`, `CopyButton.tsx` (new) |

### 2.2 Tokens, fonts, global CSS

- **Colour channels.** `globals.css` holds every colour as an RGB channel, including the marketing extension and `rule-strong`.
  - `tailwind.config.ts` reads only from these channels; raw hex is gone from components.
  - `vermilion` is now `#B91C1C`; `vermilion-deep` is an alias for it.
- **Text floor.** `text-xs` is redefined to **13 px**, so all `text-[11px]` is gone.
- **Hover.** `future.hoverOnlyWhenSupported: true`, so hover styles only apply on devices that can hover.
- **Inter.** Loaded with `next/font` in `app/layout.tsx` as `--font-inter`.
- **Hydration.** `<html suppressHydrationWarning>` stops the error caused by the marketing `js` class.
- **Link previews.** `metadataBase` is set only when `NEXT_PUBLIC_SITE_URL` exists.
- **Motion tokens** are CSS variables, exposed in Tailwind as `duration-{instant,quick,standard,deliberate}` and `ease-{enter,move,sheet,standard}`.
- **Motion components** M2–M8 live under `@layer components`:
  - `.mc-dialog` and `.mc-sheet`;
  - `.mc-toast`;
  - `.mc-insert` and `.mc-insert-tint`;
  - `.mc-draw`;
  - `.mc-swap`.

  They use `@starting-style` and `transition-behavior: allow-discrete`. The dashboard uses **no Motion JS**.

### 2.3 Landing page (`frontend/src/components/marketing`, `(marketing)/marketing.css`)

- **Scroll reveals:** 30 → 8, kept on section headings, the tamper report and the clinician brief.
- **Hero:** the copy no longer drifts or fades on scroll. The h1 is capped at `5.5rem`, so it renders at 77 px instead of 86 px.
- **Header:** hide/show is now a CSS transform instead of Motion `y`.
- **Mobile menu:**
  - 360 ms open and 240 ms close, both ease-out;
  - while open, the skip link, header, `#main` and footer are `inert`;
  - focus returns to the Menu button on close.
- **Tamper test:** changed fingerprint characters flip in at once (CSS `.mk-flip`, no per-position delay). The footnote is limited to `60ch`.
- **FolderToRecord:** the lifted shadow fades on its own layer; `box-shadow` itself is no longer animated.
- **How it works:** simultaneous 240 ms crossfade with blur; steps are `60vh`, down from `76vh`.
- **`marketing.css`:** colours read from token variables; button press scales to 0.97; hover effects are limited to mouse devices; links take 0.3 s; reveals take 0.6 s and rise 16 px.
- **Easing:** one `EASE` constant in `lib/motion.ts`, replacing 5 copies.

### 2.4 Tests (new)

| File | Covers |
|:---|:---|
| `vitest.config.mts`, `src/test/setup.ts`, `src/test/axe.ts` | jsdom; a `<dialog>` stub (jsdom lacks modal behaviour); an `axeViolations()` helper that skips colour contrast |
| `lib/specimen.test.ts` | The browser hash equals `node:crypto` for the sealed report; the SHA-256 fallback is correct at padding edge cases |
| `lib/trend.test.ts`, `lib/consent.test.ts` | Arithmetic, expiry dates, share refusal, unique log ids |
| `components/*.test.tsx` | Upload rejects `.exe` and adds a PDF unverified; list badges, count and empty state; modal reset, notice and missing receipt; chart buttons; axe clean |

### 2.5 Dependencies

- **Removed:** `clsx` and `tailwind-merge` (both unused).
- **Added (dev):** `vitest@5`, `jsdom@31`, `@testing-library/react@16`, `@testing-library/dom@10`, `@testing-library/user-event@14`, `axe-core@4`.

### 2.6 Docs touched

- `DESIGN.md` → **v1.3** (code caught up; new motion token rows).
- Plan 03 → v1.1 (no ease-in exit; NumberFlow dropped).
- Plans 05 and 06 now carry implementation-status headers.
- `docs/README.md` has new map rows and changelog entries.
- `README.md` project status updated.
- `AGENTS.md` repository-reality section now mentions the tests.
- `.gitignore` adds `*.tsbuildinfo`.

---

## 3. Decisions taken (and where the plans were overridden)

| ID | Decision | Why |
|:---|:---|:---|
| D-A | Two surfaces kept (editorial landing, Inter dashboard) | Default; Slice 11 waits on the owner |
| **D-B** | **Kept** the hand-written SHA-256 fallback (the plan said delete) | Without it, on plain HTTP (a LAN dev URL) `crypto.subtle` is missing and the tamper demo would wrongly say "Matches". Now tested |
| **D-C** | **Both lockfiles kept** (the plan said pnpm only) | The owner explicitly chose to keep the untracked `frontend/package-lock.json` |
| D-D | Brief wins: tilted specimen kept, reveals cut | DESIGN.md and the landing brief outrank the taste lens |
| **D-E** | Removed "Your glycemic trend is heading in the right direction" | DESIGN.md bans evaluative health words in patient copy |
| — | Rewrote the 3 mock report summaries to state facts, and changed the dashboard footer | Same DESIGN.md rule; the old footer claimed client-side encryption the prototype doesn't do. **The owner may want different wording** |
| — | Toasts are hand-built, not Sonner | No new dependency; keeps the dashboard at 0 KB of Motion JS |

---

## 4. How to verify

> **Run every `npm`/`pnpm` command from `frontend/`.** The repo root has **no `package.json`** (it is a docs + app monorepo; `backend/` and `contracts/` will get their own). From the root, `npm run dev|build` fails with `ENOENT … Medichain\package.json`, and `npm install` / `npm audit fix` there only create a stray, empty `package-lock.json`. If one appears at the root, delete it.

```powershell
cd C:\Users\blazi\Downloads\Medichain\frontend
npm test              # expect: 7 files, 29 tests passed (a jsdom canvas warning from axe is harmless)
npx tsc --noEmit -p . # expect: no output
npx next build        # expect: success; a local metadataBase warning is expected
```

Browser checks that passed at 375 px (`npx next dev -p 3111`):
- Opening a report moves focus into the dialog. Opening the receipt from it, then **one Escape**, closes only the drawer, and focus returns to "View technical receipt".
- Revoke → open report → Share shows an in-dialog alert. Grant shows "Access ends in 7 days, on <date>". Focus moves to the next action.
- Chart labels are 13 px or more; no text is under 13 px; tabs are 44 px; no horizontal scroll.
- Landing: the menu makes the page `inert` and returns focus to Menu; the tamper test flips only the changed characters.
- Impeccable detector (`detect --json <url>`): only accepted warnings remain.
  - **Landing:** italic-serif h1 (a false positive: one word is italic) and an oversized h1 (77 px).
  - **Dashboard:** "overused font: Inter" (DESIGN.md requires Inter) and the cream palette (the brief's Warm Paper).

---

## 5. Committing

`AGENTS.md` says **one slice = one commit**. The work landed as one working tree, so split it by file group. Suggested order (adjust where a file serves several slices; `dashboard/page.tsx` touches 2, 3, 4 and 7, so commit it once with Slice 4 or squash 2–4):

1. `test(frontend): add Vitest harness and lock the tamper-demo hash contract`: `package.json`, `pnpm-lock.yaml`, `vitest.config.mts`, `src/test/*`, `lib/specimen.test.ts`.
2. `fix(dashboard): derive trend numbers from data and correct the HbA1c status`: `lib/trend*`, `mockData.ts`, `HeroTrajectory*`.
3. `fix(dashboard): consent enforced on share, real expiry, honest unverified uploads, native dialogs`: `lib/consent*`, `types`, `Toast`, `ReportDropzone*`, `ReportList*`, `ReportDetailModal*`, `ReceiptDrawer`, `CopyButton`, `DoctorAccessCard`, `Header`, `dashboard/page.tsx`.
4. `refactor(design): token channels, Inter via next/font, 13px floor, CSS motion tokens`: `globals.css`, `tailwind.config.ts`, `app/layout.tsx`, `.gitignore`.
5. `refine(landing): calmer reveals, static hero copy, motion timing and token colours`: `components/marketing/*`, `marketing.css`, `lib/motion.ts`.
6. `docs: Plans 05/06, DESIGN.md v1.3, Plan 03 v1.1, status updates`: `docs/**`, `DESIGN.md`, `README.md`, `AGENTS.md`, this file.

End every commit message with the attribution line your harness gives you. Don't stage `frontend/package-lock.json` (untracked by the owner's choice) or the root stub (§6). Push or open a PR only if the owner asks.

---

## 6. Leftovers and known issues

| # | Item | Action |
|:---:|:---|:---|
| 1 | ~~Stray empty `package-lock.json` at the repo root~~ **Deleted 19 Nov.** It is recreated whenever `npm install` or `npm audit fix` runs from the root (the owner did this once by mistake) | Always `cd frontend` first (§4). If it reappears, delete it |
| 2 | **Tamper-test verdict not visually confirmed.** In the hidden browser pane, `requestAnimationFrame` never fired, so Motion's `AnimatePresence mode="wait"` verdict stayed on "Matches" after an edit. The verdict logic is unchanged, and the changed characters did flip | Re-check with the pane **visible**, or in a real browser: edit HbA1c → "Doesn't match the sealed copy." |
| 3 | ~~`npm audit`: 3 vulnerabilities in Next.js 15.1.0~~ **Fixed 19 Nov:** Next.js 15.5.29 (latest 15.x); `npm audit` reports 0 | `package.json` has `overrides` / `pnpm.overrides` forcing `postcss` ^8.5.33, because Next 15.5 bundles a pinned, vulnerable 8.4.31. **Remove the override when moving to Next 16** |
| 4 | Locally, `metadataBase` falls back to localhost (warning only) | On Vercel, Next should use the deploy URL `[VERIFY]` with a preview deploy; or set `NEXT_PUBLIC_SITE_URL` |
| 5 | `@starting-style` / `allow-discrete` support | Older browsers open and close dialogs instantly (acceptable fallback) `[VERIFY]` on Safari and Firefox |
| 6 | Receipt drawer still says "Verified in your browser" for **seed** reports (mock fixtures, no real hashing) | Real verification is the deferred "Seal" (Plan 06 §6). Consider labelling seed receipts as samples; ask the owner before changing copy |
| 7 | `CONTEXT_STALE` from Impeccable (DESIGN.md "dead paths": `next/font`, `bg-ink/30`, `bg-sage/50`) | Those are class names, not paths (a false positive). The owner can run `/impeccable doctor` |
| 8 | Slice 11 (real dashboard UI on the landing page) | Blocked on D-A; scope it with `/impeccable shape` |

---

## 7. Gotchas for the next agent

- **Line endings:** files are CRLF (`core.autocrlf=true`). Scripted find-and-replace must normalise `\r\n` first, or matches fail silently.
- **Working directory:** commands run in `frontend/`, never the repo root (no root `package.json`).
- **Two lockfiles:** to change dependencies, run `pnpm add -D --lockfile-only <pkg>` (updates the tracked `pnpm-lock.yaml`) **then** `npm install` (syncs `node_modules` and the owner's `package-lock.json`). Don't run `pnpm install`; it would restructure `node_modules`.
- **Vitest 5** uses oxc, not esbuild: the JSX runtime is set via `oxc: { jsx: { runtime: 'automatic' } }`. The config is `.mts` (ESM). `tsconfig` keeps `jsx: preserve` for Next.
- **No jest-dom:** assert with `.textContent` / `toBeTruthy()`, not `toHaveTextContent` or `toBeInTheDocument`.
- **jsdom `<dialog>`:** `showModal`/`close` are stubbed in `src/test/setup.ts`. Escape stacking and focus trapping can only be tested in a real browser.
- **Chrome groups dialogs opened without user activation:** with synthetic JS `.click()`, one Escape closes both dialogs. Use real clicks (`computer` left_click by ref) when checking Escape stacking.
- **Hidden browser pane:** `requestAnimationFrame` doesn't run, so Motion animations and `AnimatePresence` freeze. Prefer `read_page`/JS checks, or ask the owner to show the pane.
- **`text-xs` is 13 px** here, not Tailwind's 12 px; `text-[11px]` is banned.
- **`hover:` is gated** to devices that can hover. Press feedback is `transition active:scale-[0.97]`.
- **Toasts sit under modal dialogs.** A `<dialog>` opened with `showModal()` is in the top layer, so messages for actions inside a dialog must render **in the dialog** (see `notice` on `ReportDetailModal`).
- **The Impeccable PostToolUse hook** scans every UI edit; address its findings rather than suppressing them.
- **Rules that bite:** no fake progress timers; no "Verified" without an issuer signature; no evaluative health words in patient copy; numbers come from code (`lib/`), never typed into UI strings.

---

## 8. Suggested next steps

1. Clear §6 items 1–2, then commit (§5).
2. Upgrade Next.js for the audit findings (its own slice; re-run tests and build).
3. Re-run `/impeccable audit` (target 16/20 or better) and `/ponytail-audit` (target: no must-fix findings) to confirm the plans' exit check (Plan 05 §7).
4. Ask the owner about D-A, then scope Slice 11.
5. Wire `npm test` into CI once `.github/workflows/` exists.
