# Frontend Audit Remediation Plan

> **Version:** 1.1 · **Date:** 19 Nov 2026 · **Status:** Slices 0–10 implemented (19 Nov 2026); Slice 11 waits on D-A
>
> **Update (19 Nov 2026, later):** **D-A resolved as one visual system.** The owner asked for a premium dashboard; the patient app now uses the landing page's editorial world (DESIGN.md v1.4). That covers most of Slice 11's intent; showing the dashboard inside the landing page remains open.
>
> **As implemented, decisions taken:** D-A two surfaces kept (superseded above); **D-B reversed**, the SHA-256 fallback is kept and tested, because deleting it makes the tamper demo report "Matches" on plain-HTTP origins where Web Crypto is absent; **D-C** both lockfiles kept at the owner's request (`pnpm-lock.yaml` is updated with every dependency change); **D-D** brief wins (tilt kept, reveals 30 → 8); **D-E** the evaluative sentence is removed, because DESIGN.md bans evaluative health words in patient copy. Toasts are a hand-built live region (no Sonner dependency).
> **Scope:** `frontend/`: landing page (`src/app/(marketing)`, `src/components/marketing`) and patient dashboard (`src/app/dashboard`, `src/components`).
> **Sources:** three audits run on 19 Nov 2026 against commit `c777106`:
> - **Impeccable audit** (`/impeccable audit`): technical design quality, 11/20. Local copy in `.impeccable/audit/`.
> - **Taste lens** (`/design-taste-frontend` checklist, applied by reading only; its gate scripts were not run).
> - **Ponytail audit** (`/ponytail-audit`): correctness, safety, tests, lean code. 19 findings.
>
> Every finding from all three is listed in the [traceability table](#5-traceability-every-finding--slice), so this document stands on its own.

---

## 1. How to use this plan

- **One slice = one commit**, as [AGENTS.md §2](../../AGENTS.md#2-how-to-work) requires. Write the tests first, then the change, and update docs in the same commit.
- Slices run **in order** unless §3 marks them as parallel. Several slices edit `dashboard/page.tsx`, so running them out of order causes conflicts.
- **Definition of Done** for every slice ([AGENTS.md §6](../../AGENTS.md#6-definition-of-done-any-slice)):
  - `npm test` and `npx tsc --noEmit` pass.
  - The keyboard path works and axe is clean for any changed UI.
  - The change was looked at in a browser at 375 px and 1440 px.
  - Docs are updated if behaviour changed.
- Tags follow the [docs conventions](../README.md#3-conventions): `[ASSUMPTION]` marks a planning choice, `[VERIFY]` marks something to check before relying on it.

## 2. Decisions needed before or during the work

| # | Decision | Default if nobody decides | Blocks |
|:---:|:---|:---|:---|
| D-A | **One visual system or two?** The landing page (Source Serif 4 + IBM Plex, 3 px radius, ink and paper) and the dashboard (Inter, `rounded-2xl` cards) read as different products. | Keep two surfaces as DESIGN.md v1.2 already allows. Converge them later through [Design Plan 02](./02-Design-System-v2-Implementation-Plan.md). | Slice 11 only |
| D-B | **Keep the hand-written SHA-256 fallback?** It is only used when the site is opened over plain HTTP on a LAN address. It was verified correct against Node's crypto on 300 inputs. | Delete it (−65 lines). The test from Slice 0 keeps covering the Web Crypto path. | Slice 10 |
| D-C | **Package manager.** `pnpm-lock.yaml` is tracked; an untracked `package-lock.json` exists locally. | pnpm, matching the tracked lockfile. Delete `package-lock.json`. | Slice 10 |
| D-D | **Taste-lens items that conflict with the landing page's art direction** (tilted specimen label, scroll reveals). | The brief wins: keep the tilt, and reduce reveals (see Slice 9). | Slice 9 |
| D-E | **Evaluative copy on the dashboard** ("Your glycemic trend is heading in the right direction"). | Show it only when the deterministic delta is negative, and get product sign-off on the wording `[VERIFY]`. | Slice 1 |

## 3. Slice overview

| Slice | Goal | Closes | Size | After | Main files |
|:---:|:---|:---|:---:|:---:|:---|
| 0 | Test harness and the first safety test | PT-12 | S | — | `package.json`, `vitest.config.ts`, `src/lib/specimen.test.ts` |
| 1 | Clinical numbers are true and computed | PT-1, PT-8, IMP-16 | M | 0 | `lib/trend.ts`, `mockData.ts`, `HeroTrajectory.tsx` |
| 2 | Consent actions are honest and announced | PT-2, PT-5, IMP-4 | M | 0 | `lib/consent.ts`, `dashboard/page.tsx` |
| 3 | Uploads stop claiming verification | PT-3, PT-10, IMP-2, IMP-7 | M | 2 | `ReportDropzone.tsx`, `ReportList.tsx`, `ReportDetailModal.tsx`, `types` |
| 4 | Dialogs on native `<dialog>` | PT-4, PT-9, IMP-3, IMP-5, IMP-18 | M | 3 | `ReportDetailModal.tsx`, `ReceiptDrawer.tsx`, `MarketingNav.tsx` |
| 5 | Trajectory chart readable and accessible | PT-6, PT-15, IMP-1, IMP-6, IMP-9 | M | 1 | `HeroTrajectory.tsx` |
| 6 | Platform hygiene | PT-7, PT-11, PT-13, IMP-8, IMP-13, part of IMP-17, part of PT-19 | S | 0 | `layout.tsx`, `globals.css`, `.gitignore`, a few classes |
| 7 | Dashboard layout and accessibility floor | PT-14, IMP-10, IMP-11, IMP-12 | M | 4, 5 | `tailwind.config.ts`, `Header.tsx`, dashboard components |
| 8 | Design tokens and DESIGN.md reconciled | IMP-14 | M | 7 | `globals.css`, `tailwind.config.ts`, `marketing.css`, `DESIGN.md` |
| 9 | Landing page refinements | IMP-19, TS-1 to TS-4 | S | 0 (parallel) | `components/marketing/*`, `marketing.css` |
| 10 | Lean clean-up | PT-16 to PT-19, rest of IMP-17 | S | 1–9 | various |
| 11 | *(after D-A)* Show the real product on the landing page | IMP-15, TS-5 | L | 8 | new marketing section |

**Motion:** the motion components in [Design Plan 06](./06-Motion-Audit-and-Component-Build-Plan.md#7-build-order) (M0–M10) ship in the same commit as the slice whose markup they animate: M0 with Slice 6, M2/M3/M9 with Slice 4, M4/M8 with Slice 2, M6 with Slice 5, M1/M5 with Slice 7, M10 with Slice 9.

**Parallel work:** Slice 9 touches only marketing files, so it can run alongside Slices 1–7. Everything else is sequential, because the dashboard files overlap.

**Rough total:** about 3–4 focused days for Slices 0–10 `[ASSUMPTION]`.

---

## 4. Slices

### Slice 0: Test harness and the first safety test
**Why:** the repo has no tests, but AGENTS.md requires tests first. The tamper demo's central promise is that the server's hash equals the browser's hash of the same report, and nothing protects it today (PT-12).

**Steps**
1. Add dev dependencies `vitest`, `@vitejs/plugin-react`, `jsdom`, `@testing-library/react`, `@testing-library/user-event` and `vitest-axe` `[VERIFY current versions]`. Add the script `"test": "vitest run"`.
2. Create `vitest.config.ts` with the `@/*` alias from `tsconfig.json` and the jsdom environment. In the test setup, extend `expect` with `vitest-axe`.
3. Write the first test, `src/lib/specimen.test.ts`:
   - `sha256Hex(canonicalReport(ORIGINAL_VALUES))` equals Node's `createHash('sha256')` of the same text;
   - changing any one value changes the hash;
   - `sha256HexSync` matches Node on lengths 0, 55, 56, 64 and 200, the padding edge cases. Drop this case if D-B deletes the fallback.

**Done when:** `npm test` passes, and breaking `canonicalReport` (for example, removing `.trim()`) makes it fail.
**Commit:** `test(frontend): add Vitest harness and lock the tamper-demo hash contract`

---

### Slice 1: Clinical numbers are true and computed
**Why:**
- HbA1c 7.4% next to the range "< 7.0" shows a green **Normal** chip (PT-1).
- Hand-typed numbers disagree with the data (PT-8, IMP-16):
  - "down 14%" is really 12.6%;
  - "Down 1.2%" is really 1.2 percentage points;
  - the chart's aria-label and its 6.8–9.0 range are fixed.
- This breaks rule **R1**: numbers must come from code.

**Tests first:** `src/lib/trend.test.ts`
- `trendSummary([8.6, 8.0, 7.4])` gives `{ deltaPoints: -1.2, first: 8.6, last: 7.4 }`, rounded to one decimal place.
- `chartDomain` includes the 7.0 target and any value outside the old range (for example 6.5, or 9.4), with padding.
- One point and zero points do not throw. Zero points renders an empty state.

**Steps**
1. Add `src/lib/trend.ts` with `trendSummary(points)` and `chartDomain(points, target)`. It contains no clinical judgement, only arithmetic.
2. In `mockData.ts`, set `rep-001` HbA1c 7.4 to status `"High"`. Correct the `rep-002` summary to "about 13%". Status stays **data from the lab**; the app must not derive it, because diagnosis is out of scope ([AGENTS.md §4](../../AGENTS.md#4-aiml-rules-r1r10-summary)).
3. In `HeroTrajectory.tsx`:
   - render "Down 1.2 points since Oct 2025" from `trendSummary`;
   - build the aria-label and the y-domain from data;
   - handle the evaluative sentence per D-E.

**Done when:** no clinical number in the dashboard is typed by hand outside `mockData.ts`, and the tests pass.
**Commit:** `fix(dashboard): derive trend numbers from data and correct the HbA1c status`

---

### Slice 2: Consent actions are honest and announced
**Why:**
- "Share with Doctor" reports success after access is revoked, and writes no log entry (PT-2).
- Granting access always shows a hard-coded expiry of 21 Sep 2026, which is in the past (PT-5).
- Toasts are not announced to screen readers and vanish after 4 s (IMP-4).

**Tests first:** `src/lib/consent.test.ts`
- `grant(access, now)` sets `active`, an expiry 7 days from `now`, and prepends a log entry.
- `revoke` clears `active` and logs the revocation.
- `share(access, report, now)` returns an error when access is inactive, and returns a new log entry when it is active.

**Steps**
1. Add `src/lib/consent.ts`, a set of pure functions that take `now` as a parameter so tests are deterministic. Format dates with `toLocaleDateString('en-IN', { dateStyle: 'medium' })`. Compute `daysRemaining` from the expiry.
2. In `dashboard/page.tsx`, call these functions. While access is inactive, Share shows "Grant access first" with a button that goes to the Doctor tab.
3. Turn the toast into an always-mounted `<div role="status" aria-live="polite">`, so the message is announced. Every consent toast's content also lands in the audit timeline, so nothing is lost when the toast disappears.

**Done when:** revoke → open a report → Share is refused; the audit timeline shows grant, revoke and share with real dates; a screen reader announces each toast; the tests pass.
**Commit:** `fix(dashboard): enforce consent state on share and log every consent action`

---

### Slice 3: Uploads stop claiming verification
**Why:**
- Two `setTimeout` timers fake "Encrypting…" and "Anchoring…".
- The receipt is made of `Math.random()` hashes.
- Every report shows **Verified Authentic**, and the list never reads `verifiedAuthentic`.
- On drop, any file type is accepted, so dropping `setup.exe` creates a verified report.
- Uploads get invented biomarker values from an invented lab.
- A second drop during processing runs two uploads at once.
- The upload area is a `role="button"` wrapping a real button, with no live status.

Together these are PT-3, PT-10, IMP-2 and IMP-7. They break DESIGN.md's *No Fake Progress* and *No Origin Over-Claims* rules, and **R3**: values need human confirmation.

**Tests first:** `src/components/ReportDropzone.test.tsx` and `ReportList.test.tsx`
- Dropping `setup.exe` shows an error under the zone, and the report list is unchanged.
- Dropping `panel.pdf` adds a report with `verifiedAuthentic: false`, no receipt and no biomarkers.
- The list shows the "Verified Authentic" badge only when the flag is true; otherwise it shows "Not yet verified" with an icon and text.
- axe finds no `nested-interactive` violation.

**Steps**
1. In `types/index.ts`, make `receipt` optional on `LabReport`.
2. In `ReportDropzone.tsx`:
   - delete both timers, the spinner, the random-hash receipt and the invented biomarkers;
   - check the MIME type against PDF, PNG and JPEG, and the size against 20 MB `[ASSUMPTION]`, showing an error under the zone with `role="alert"` when either check fails;
   - add the report immediately as "Added, waiting for the lab's signature".
3. Make the zone a real `<button type="button">` that opens the file input, and keep the drag handlers on a wrapper. Remove the nested "Add another report" button; the zone returns to idle by itself. Announce the result through the status region from Slice 2. The concurrent-upload bug disappears with the timers.
4. In `ReportList.tsx`, read `report.verifiedAuthentic`.
5. In `ReportDetailModal.tsx`:
   - hide "View Technical Receipt" when there is no receipt;
   - show "Values not read yet" when `keyBiomarkers` is empty;
   - remove the hard-coded "Verified: 100% Cryptographic Match" and "Digital signature verified" lines from the preview.
6. Wording follows the trust ladder in [Design Plan 04 §9](./04-AI-Interaction-Patterns.md#9-trust-ladder--checks-we-ran) `[VERIFY ladder labels]`.

**Done when:** no part of the dashboard claims verification it doesn't have; the tests and axe pass; `Math.random` and `setTimeout` are gone from upload code.
**Commit:** `fix(dashboard): uploads are added unverified with no simulated pipeline`

---

### Slice 4: Dialogs on native `<dialog>`
**Why:**
- Focus never moves into the dialogs, so keyboard users are stuck behind them.
- One Escape closes the receipt drawer and the report modal together, because both listen on `window`. Verified in a browser: 2 open → 0.
- The PDF preview state survives between reports.
- The receipt drawer uses `<label>` elements with no control.
- The mobile menu doesn't trap focus.

These are PT-4, PT-9, IMP-3, IMP-5 and IMP-18. The native `<dialog>` element with `showModal()` traps focus, makes the page behind inert, closes only the top layer on Escape, and restores focus, so this slice mostly deletes code.

**Tests first:** `ReportDetailModal.test.tsx`
- Opening the modal moves focus inside it, and closing returns focus to the report button.
- Opening report B after viewing report A's PDF starts on the summary.
- jsdom's `HTMLDialogElement` is incomplete `[VERIFY]`: stub `showModal` and `close` in setup, and check Escape stacking manually in a browser (in the Done list).

**Steps**
1. `ReportDetailModal`:
   - render `<dialog>`, calling `showModal()` and `close()` in an effect keyed on `isOpen`;
   - map the `cancel` event to `onClose` (Escape for the PDF preview first closes the preview);
   - close on a click outside the panel (`e.target === dialogRef.current`);
   - style the backdrop with `backdrop:bg-ink/30`;
   - delete the manual backdrop `div` and the `window` key listener.
2. `ReceiptDrawer`: the same pattern, styled as a right-hand sheet (`m-0 ml-auto h-dvh max-h-none`). Turn the label/value pairs into a `<dl>`, and make hash values focusable (`tabIndex={0}`) so keyboard users can select and copy them.
3. In `dashboard/page.tsx`, render `<ReportDetailModal key={selectedReportDetail?.id} …>`. This resets the PDF-preview state per report (PT-9).
4. In `MarketingNav.tsx`, while the menu is open, set `inert` on the header bar, `#main` and the footer. Keep the Motion animation; the existing focus-first and focus-restore code stays.

**Done when:** in a browser, one Escape with both layers open closes only the drawer; Tab never leaves an open dialog or menu; focus returns to the trigger; axe is clean.
**Commit:** `fix(a11y): move dashboard dialogs to native <dialog> and trap focus in the site menu`

---

### Slice 5: Trajectory chart readable and accessible
**Why:**
- The 640-unit SVG shrinks to about 0.46× on a 375 px phone, so 11–12 px labels render at about 5 px (measured).
- `role="img"` contains `role="button"` children, which screen readers ignore.
- The hover `scale-125` pivots on the SVG origin (`transform-origin: 0 0`, measured), so the dot jumps.

These are PT-6, PT-15, IMP-1, IMP-6 and IMP-9.

**Tests first:** `HeroTrajectory.test.tsx`
- It renders one `<button>` per point, labelled with date and value.
- Clicking a point sets `aria-pressed` and updates the large value.
- axe is clean.

**Steps**
1. Keep the SVG only for the line and the target band, marked `aria-hidden="true"`.
2. Render the points as an HTML `<ol>` of `<button aria-pressed>`, absolutely positioned by percentage (`left: x / width × 100%`, `top: y / height × 100%`). Value and date labels become HTML text at 13 px or more at every width.
3. Give buttons at least a 44 × 44 px hit area, and put the hover scale on the HTML dot with `origin-center`.
4. Use the Slice 1 domain. Delete the unused `onSelectPoint` prop (part of PT-16).

**Done when:** labels are at least 13 px at 375 px (check with `getBoundingClientRect`); the keyboard can select every point; the dot grows in place; axe is clean.
**Commit:** `fix(dashboard): make the HbA1c chart legible on phones and keyboard-accessible`

---

### Slice 6: Platform hygiene
**Why:**
- **Hydration error (PT-7, IMP-13).** The inline `js`-class script makes React report an error on every landing load.
- **Link previews (PT-11).** `metadataBase` falls back to `http://localhost:3000`, which breaks social previews on any deploy without `NEXT_PUBLIC_SITE_URL`.
- **Dead classes (PT-13, IMP-8).** `shadow-xs`, `backdrop-blur-xs` and `animate-fade-in` generate nothing on Tailwind 3.4.19.
- **Reduced motion (IMP-17, part).** The rule in `globals.css` is a blanket 0.01 ms kill.
- **Build leftovers (PT-19, part).** `tsconfig.tsbuildinfo` is not ignored.

**Steps**
1. In `app/layout.tsx`, add `<html lang="en" suppressHydrationWarning>`. Set `metadataBase` only when `NEXT_PUBLIC_SITE_URL` is set, so Next.js falls back to the deploy URL itself.
2. Replace `shadow-xs` with `shadow-sm`. Delete `backdrop-blur-xs`, which DESIGN.md forbids anyway, and `animate-fade-in`, which has no definition and whose toast now lives in a status region. Some of these may already be gone after Slices 2–4.
3. In `globals.css`, under reduced motion, stop transforms and animations but leave colour transitions alone. Colour fades are not motion, and the global kill removes useful feedback.
4. Add `*.tsbuildinfo` to `.gitignore`.

**Done when:** the landing page loads with no console errors; `og:image` resolves to the deploy URL on a preview deploy `[VERIFY on Vercel]`; `grep` finds none of the three dead classes.
**Commit:** `chore(frontend): fix hydration warning, metadataBase fallback and dead Tailwind classes`

---

### Slice 7: Dashboard layout and accessibility floor
**Why:**
- **Text below 13 px (IMP-11).** 46 uses of `text-xs` (12 px) and 11 of `text-[11px]`, against the 13 px minimum.
- **Card-in-card (IMP-12).** Confirmed by the detector on the upload zone, and also in the modal, drawer tiles and doctor panel.
- **Header (IMP-10).** "Doctor Access" wraps against the screen edge at 390 px; the active tab is shown by background colour only; tabs are 40 px tall.
- **Search count (PT-14).** Searching "xyz" says "0 panels stored".

**Steps**
1. **Text floor in one line.** In `tailwind.config.ts`, set `fontSize.xs: ['0.8125rem', { lineHeight: '1.125rem' }]`, which lifts all 46 uses at once. Then replace each `text-[11px]` with `text-xs`.
2. **Header.**
   - Add `aria-current="page"` and a 2 px underline on the active tab, so state is not colour alone.
   - Make tabs `min-h-[44px]`.
   - Below `sm`, put the tabs on their own full-width row under the logo row, or shorten the label to "Doctor" `[decide by screenshot]`.
3. **Flatten card-in-card.** Remove the boxes from:
   - the icon tiles in the upload zone, report list and doctor banner;
   - the summary panel in the modal (use a left rule and spacing);
   - the paused-sharing panel;
   - the receipt drawer's network and block tiles (now `<dl>` rows).
4. **Search.** `ReportList` takes `total` and `shown`: "2 of 3 reports". With zero matches it shows "No reports match 'xyz'" and a Clear button.
5. **Small text links.** "Back to MediChain Overview", "Return to Summary" and "View Technical Receipt" get `inline-flex min-h-[44px] items-center`.
6. Use `/impeccable layout` and `/impeccable adapt` for this slice, then run the detector.

**Tests:** `ReportList.test.tsx` covers the count and empty state. Also run axe, the Impeccable detector on `/dashboard` (expect no `nested-cards`; `cream-palette` is the brief's own Warm Paper), and screenshots at 375 and 1440.
**Commit:** `fix(dashboard): 13px text floor, flat surfaces, accessible tabs and search empty state`

---

### Slice 8: Design tokens and DESIGN.md reconciled
**Why (IMP-14):**
- **Vermilion:** `globals.css` uses `#DC2626`, while DESIGN.md v1.1 says `#B91C1C`.
- **Inter:** declared in the font stack but never loaded.
- **Marketing hex:** `marketing.css` repeats about 20 hex values instead of using the tokens; `ClosingCta` and `TamperTest` use raw hex.
- **Undocumented tokens:** `tailwind.config.ts` adds tokens that DESIGN.md doesn't list: `paper-2`, `rule-warm`, `ink-950/900/800`, `mist`, and the `deep`, `bright` and `soft` variants.
- **Stale DESIGN.md:** it references paths that no longer exist (flagged by Impeccable's context check).

**This slice is the interim fix.** The full token pipeline and the Tailwind v4 migration stay in [Design Plan 02 §4](./02-Design-System-v2-Implementation-Plan.md#4-build-pipeline--tailwind-v4-migration) (work items 9.4 and 9.5). Don't migrate here.

**Steps**
1. Set `--color-vermilion-rgb: 185 28 28`. Remove the comment that explains the old mismatch, and check that `vermilion.deep` still earns its place.
2. Load Inter with `next/font/google` in `app/layout.tsx` as `--font-sans`, as [Design Plan 02 §4.3](./02-Design-System-v2-Implementation-Plan.md#43-fonts-fixes-a5) specifies. The marketing fonts stay scoped in `(marketing)/layout.tsx`.
3. Add the extended colours as `--color-*-rgb` channels in `globals.css`. Make `tailwind.config.ts` and `marketing.css` read them (`rgb(var(--color-ink-950-rgb))`), and replace raw hex in components. `themeColor` in `page.tsx` stays a literal, because metadata needs a string.
4. Run `/impeccable document` to regenerate DESIGN.md from the code, keeping the hand-written rules. Then run `/impeccable doctor` to clear the stale references.

**Done when:**
- `grep -rE "#[0-9a-fA-F]{6}" src --include=*.tsx` finds only the metadata `themeColor`;
- `marketing.css` uses tokens;
- DESIGN.md lists every token the code uses;
- `/impeccable doctor` reports nothing stale.

**Commit:** `refactor(design): one token source for both surfaces, load Inter, refresh DESIGN.md`

---

### Slice 9: Landing page refinements *(can run in parallel)*
**Why:**
- **IMP-19:** the hero h1 renders at 86 px and fills 32% of the viewport, and the tamper-test footnote runs to 92 characters a line.
- **TS-1:** 30 elements fade in on scroll, nearly every heading and paragraph.
- **TS-2:** the hero copy drifts and fades to 15% opacity while the visitor reads it.
- **TS-3:** the tilted specimen label and slips.
- **TS-4:** "How it works" spans about 3.5 screens.

**Steps**
1. Cap the `.mk-h1` clamp at about `5.5rem` `[VERIFY against the landing brief in .impeccable/surfaces/landing.md]`. Change the footnote's `max-w-[34rem]` to `max-w-[60ch]`.
2. **TS-1:** keep `Reveal` on section headings and on each section's single focal artefact (the specimen, the folder stage, the pinned step visual, the tamper report, the brief). Body paragraphs and lists render static. Target: 12 reveals or fewer.
3. **TS-2:** in `Hero.tsx`, remove `contentY` and `contentOpacity`. Keep the photograph's parallax.
4. **TS-3:** keep the tilt, per D-D. The specimen label is the intended editorial artefact.
5. **TS-4:** reduce the step `lg:min-h-[76vh]` to `60vh` `[ASSUMPTION]`, then check that the pinned visual still syncs.
6. The detector's "italic serif display" warning is a false positive in context: only the word *prove* is italic. Leave it.

**Done when:** the detector reports only the accepted warning; screenshots at 375, 1024 and 1440 are checked; reduced motion still shows all content.
**Commit:** `refine(landing): calmer reveals, static hero copy, measured h1 and line length`

---

### Slice 10: Lean clean-up
**Why:** code nobody runs still has to be read and maintained (PT-16 to PT-19, and the rest of IMP-17).

**Steps** (search the whole tree for each item before deleting it)
1. Remove the `clsx` and `tailwind-merge` dependencies; nothing imports them.
2. Delete `PATIENT_INFO` from `mockData.ts`. It is unused, and its ABHA-format ID (India's national health ID) is worth dropping under the synthetic-data rule.
3. Remove the unused icon imports: `Check` in `ReportDetailModal`, and `ShieldCheck` and `CheckCircle2` in `DoctorAccessCard`.
4. Export `EASE` once from `components/marketing/motion.ts` and import it in the 5 files that copy it.
5. **D-B:** delete `sha256HexSync` and the fallback branch from `lib/sha256.ts`, and drop the matching test case from Slice 0.
6. **D-C:** delete `package-lock.json` and document `pnpm install` in the README's Getting Started section.

**Done when:** `tsc`, the tests and the build pass; the Lean target is about −100 lines and −2 dependencies.
**Commit:** `chore(frontend): remove unused deps, data and duplicate constants`

---

### Slice 11: Show the real product on the landing page *(after D-A)*
**Why:**
- **IMP-15:** the landing page and the dashboard look like two different products.
- **TS-5:** the landing page never shows the actual app. Its visuals are paper documents, while the dashboard's headline feature (the trajectory) never appears.

**Outline only:**
- Once Slices 5 and 8 are done, add one landing section that renders the real, now-accessible `HeroTrajectory`, driven by synthetic data, inside a product frame.
- Copy is written per the landing brief.
- Scope it with `/impeccable shape` first.

---

## 5. Traceability: every finding → slice

**IMP** = Impeccable audit · **PT** = Ponytail audit · **TS** = taste lens. Duplicates across audits share a slice.

| ID | Finding | Severity | Slice |
|:---|:---|:---:|:---:|
| PT-1 | HbA1c 7.4 / 7.2 labelled "Normal" against "< 7.0" | Must | 1 |
| PT-2 | Share succeeds after consent is revoked; not logged | Must | 2 |
| PT-3 / IMP-2 | Uploads shown as verified; fake progress; random receipts; no type check on drop | Must / P1 | 3 |
| PT-4 / IMP-3 / IMP-5 | Dialogs don't take or trap focus; one Escape closes both layers | Must / P1 / P2 | 4 |
| PT-5 | Grant shows an expiry date in the past | Must | 2 |
| PT-6 / IMP-1 | Chart labels about 5 px on phones | Must / P1 | 5 |
| PT-7 / IMP-13 | Hydration error from the `js` class on `<html>` | Must / P2 | 6 |
| PT-8 / IMP-16 | Hand-typed numbers (14%, "1.2%", aria-label, fixed domain) | Should / P3 | 1 |
| PT-9 | PDF preview state survives between reports | Should | 4 |
| PT-10 | Second drop runs two uploads at once | Should | 3 |
| PT-11 | `metadataBase` falls back to localhost | Should | 6 |
| PT-12 | No tests; hash contract unprotected | Should | 0 |
| PT-13 / IMP-8 | Dead Tailwind classes (`shadow-xs`, `backdrop-blur-xs`, `animate-fade-in`) | Should / P2 | 6 |
| PT-14 | Search says "0 panels stored"; no empty state | Should | 7 |
| PT-15 / IMP-9 | Chart dot hover pivots on the SVG origin | Should / P2 | 5 |
| PT-16 / IMP-17 | Unused deps, `PATIENT_INFO`, `onSelectPoint`, icon imports | Nice / P3 | 5, 10 |
| PT-17 | Hand-written SHA-256 fallback | Nice | 10 (D-B) |
| PT-18 | `EASE` copied in 5 files | Nice | 10 |
| PT-19 / IMP-17 | Two lockfiles; `tsbuildinfo` not ignored | Nice / P3 | 6, 10 (D-C) |
| IMP-4 | Consent toasts silent to screen readers | P1 | 2 |
| IMP-6 | `role="img"` SVG contains `role="button"` | P2 | 5 |
| IMP-7 | Upload zone: nested interactive, no live status | P2 | 3 |
| IMP-10 | Header wraps at 390 px; colour-only active tab; 40 px targets | P2 | 7 |
| IMP-11 | Text under 13 px (57 places) | P2 | 7 |
| IMP-12 | Card-in-card across the dashboard | P2 | 7 |
| IMP-14 | Token and doc drift (vermilion, Inter, raw hex, undocumented tokens, stale DESIGN.md) | P2 | 8 |
| IMP-15 / TS-5 | Two visual systems; landing never shows the real UI | P2 / lens | 11 (D-A) |
| IMP-17 | Blanket reduced-motion kill in `globals.css` | P3 | 6 |
| IMP-18 | Receipt drawer `<label>` without controls | P3 | 4 |
| IMP-19 | h1 86 px; 92-character footnote | P3 | 9 |
| TS-1 | 30 scroll reveals | lens | 9 |
| TS-2 | Hero copy drifts and fades on scroll | lens | 9 |
| TS-3 | Tilted specimen and slips | lens | 9 (kept, D-D) |
| TS-4 | "How it works" about 3.5 screens | lens | 9 |
| — | Detector: italic serif h1 | warning | 9 (false positive) |
| — | Detector: cream palette | warning | won't fix: brief's Warm Paper `#F6F4EE` |

## 6. Out of scope

- **Tailwind v4 migration, token build pipeline, shadcn primitives, i18n:** these belong to [Design Plan 02](./02-Design-System-v2-Implementation-Plan.md).
- **Backend, contract and AI work:** these belong to [Implementation Plans](../foundation/04-Implementation-Plans.md). This plan keeps the dashboard on mock data, but makes the mock honest.
- **CI workflow:** `.github/workflows/` is still planned. Wire `npm test` into it when it exists.

## 7. Exit check

After Slice 10 (and 11, if D-A is decided):

1. Re-run `/impeccable audit`. Target **≥ 16/20** with no P0 or P1.
2. Re-run `/ponytail-audit`. Target: no Must-fix findings.
3. Run the Impeccable detector on `/` and `/dashboard`. Only the accepted warnings from §5 may remain.
4. Check by hand at 375 px and 1440 px:
   - keyboard-only pass through upload → report → receipt → share → revoke;
   - screen-reader announcements for upload and consent;
   - reduced motion on the landing page.
5. Add a line to the [Documentation Changelog](../README.md#4-documentation-changelog).
