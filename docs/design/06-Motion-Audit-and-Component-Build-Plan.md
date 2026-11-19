# Motion Audit & Component Build Plan

> **Version:** 1.1 · **Date:** 19 Nov 2026 · **Status:** M0–M10 implemented (19 Nov 2026). M4 is a hand-built live region rather than Sonner; M1 press feedback is Tailwind `transition active:scale-[0.97]` rather than a separate utility class.
> **Relationship to other plans:**
> - [Design Plan 03](./03-Motion-and-Animated-Components-Plan.md) is the motion **spec**: its thesis, tokens and component table.
> - This document is the **as-built audit** of the code at `c777106`, plus the **build order** for the motion components we can add to the prototype **now**.
> - Each component rides on a slice of the [Frontend Audit Remediation Plan (05)](./05-Frontend-Audit-Remediation-Plan.md).
> - Where this plan departs from Plan 03, it says so in §5.
>
> **Lens:** design-engineering review (frequency → purpose → easing → duration), checked against Plan 03's principles: real events only, calm, exit faster than enter, reduced motion designed rather than disabled.

---

## 1. Findings in brief

1. **The dashboard has almost no motion, and the motion it has is mostly broken or fake.**
   - Dialogs and the drawer pop in and out instantly. Their `transition-opacity` never runs, because the components return `null` when closed.
   - The toast's `animate-fade-in` class doesn't exist.
   - The spinner animates a fake pipeline.
   - The chart dot's hover scale pivots on the SVG corner.
   - No button responds to being pressed.
2. **The landing page has a lot of motion, and most of it is well made.** Its problems are timing, not taste:
   - one long stagger on every keystroke;
   - a 600 ms menu with an ease-in exit;
   - hero *text* moving on scroll, which Plan 03 §6 itself forbids;
   - `box-shadow` animated every scroll frame.
3. **The dashboard can get all its motion from CSS.** Native `<dialog>` plus `@starting-style`, `grid-template-rows` and CSS transitions cover every component we can build without a backend. The dashboard stays at **0 KB of motion JS**, well under Plan 03's 15 KB budget. Motion stays on the landing page.
4. **The Seal, upload stages, the review table and the assistant stay deferred.** Plan 03 rule 1 says motion follows real events, and those events don't exist until the hashing pipeline, server-sent events (SSE) and the registry read are built.

---

## 2. Audit of existing motion

### 2.1 Patient dashboard

| Before | After | Why |
| --- | --- | --- |
| Dialog and drawer render `null` when closed, so the `transition-opacity` backdrop never animates (`ReportDetailModal.tsx:43-53`, `ReceiptDrawer.tsx:27-37`) | Native `<dialog>` (Plan 05 Slice 4) with `@starting-style` enter and `allow-discrete` exit (component **M2/M3**) | An element that appears from nowhere feels broken; occasional surfaces deserve a standard enter and exit |
| Toast uses `animate-fade-in`, which has no definition (`dashboard/page.tsx:105`) | Sonner toast (**M4**) or the status region from Plan 05 Slice 2, entering at `translateY(8px)` + opacity | Dead class: the toast pops in, and screen readers aren't told about it |
| Toast auto-dismisses after 4 s | 6 s or more, paused on hover, focus and hidden tab (Plan 03 §5.1) | Consent confirmations need reading time |
| `animate-spin` over two `setTimeout` stages (`ReportDropzone.tsx:47-85,129`) | Removed (Plan 05 Slice 3). The upload result line crossfades in over 160 ms | Plan 03 rule 1: no progress motion without a real event |
| Drop zone: `transition-all` + `scale-[0.99]` on drag-over (`ReportDropzone.tsx:121-123`) | `transition: border-color 160ms, background-color 160ms` with no scale | Specify the properties instead of `all`; a full-width zone shrinking 1% reads as a glitch |
| Chart dot: `group-hover:scale-125` on an SVG circle, origin `0 0` (`HeroTrajectory.tsx:173`) | HTML dot (Plan 05 Slice 5) with `origin-center`, scaling 1 → 1.2 on hover over 160 ms | It currently flies toward the SVG corner instead of growing in place |
| Selected-point halo appears and disappears instantly | Halo element glides between points, `transform` 240 ms `--motion-ease-move` (**M6**) | Spatial continuity: the eye follows the selection |
| No `:active` feedback on any button | `.press` utility: `scale(0.97)` over 100 ms (**M1**) | Buttons must feel like they heard the press |
| Every `hover:` utility fires on touch devices | `future.hoverOnlyWhenSupported: true` in `tailwind.config.ts` | Tapping leaves sticky hover states on phones |
| Revoke → "Confirm Revoke" swaps instantly (`DoctorAccessCard.tsx:66-92`) | Crossfade with `blur(2px)` over 160 ms (**M8**) | Masks the two-state overlap, so the swap reads as one control changing |
| Tab change swaps the whole panel instantly; active state is colour only | Sliding 2 px underline plus a 150 ms opacity crossfade on the panel (**M5**) | Shows where you went; pairs with the `aria-current` underline from Plan 05 Slice 7 |
| New report or audit entry pops into the top of the list | `grid-template-rows: 0fr → 1fr` + opacity, 240 ms, with a one-time trust tint (**M7**) | The list doesn't jump; the new item is findable |
| Global reduced-motion rule kills every transition (`globals.css:84-93`) | Tokens shrink durations and distances; colour and opacity crossfades remain (Plan 05 Slice 6) | Reduced motion means fewer and gentler animations, not zero |

### 2.2 Landing page

| Before | After | Why |
| --- | --- | --- |
| Tamper test: each fingerprint character re-animates with delay `idx × 6 ms`, so a change at the end waits up to 378 ms (`TamperTest.tsx:239-243`) | Changed characters only (already true through their `key`), **no delay**, 140 ms opacity + 2 px drop, as a CSS keyframe on a class | Typing is keyboard-initiated and repeated; the feedback must be immediate. It also removes 128 Motion components |
| Hero copy drifts −10% and fades to 15% opacity on scroll (`Hero.tsx:27-28,76-78`) | Copy stays still; only the photograph moves | Plan 03 §6: parallax "never on text or controls" (also TS-2 in Plan 05) |
| Mobile menu enters with clip-path over 600 ms and exits at 400 ms with `[0.4, 0, 1, 1]` (`MarketingNav.tsx:151-154`) | Enter 360 ms `--motion-ease-enter`, exit 240 ms on the same ease-out curve; link stagger starts at 80 ms, not 180 ms | Ease-in exits feel sluggish at the moment the user is watching; a 600 ms menu feels slow |
| Header hide/show animates Motion `y` over 500 ms while scrolling (`MarketingNav.tsx:75-78`) | `data-hidden` attribute + CSS `transition: transform 280ms var(--motion-ease-enter)` | On Motion 12.43, shorthand `y` runs on the main thread, which is busy during scroll; a CSS transform runs on the compositor |
| `FolderToRecord` animates `boxShadow` per scroll frame on 5 cards (`FolderToRecord.tsx:104-108`) | A pseudo-element shadow layer whose **opacity** is scroll-driven | `box-shadow` repaints every frame; opacity is composite-only |
| "How it works" panel swap: `AnimatePresence mode="wait"`, 200 ms exit then 450 ms enter (`HowItWorks.tsx:76-89`) | Simultaneous crossfade over 240 ms with `filter: blur(2px)` on the outgoing layer | A 650 ms sequential swap lags behind fast scrolling; blur hides the overlap |
| `.mk-btn:active` jumps `translateY(1px)` with no transform transition (`marketing.css:347-349`) | `transform: scale(0.97)`, `transition: transform 120ms var(--motion-ease-enter)` | Press feedback should be felt, not just snap |
| `.mk-btn:hover` sweep, `.mk-link` and `.mk-navlink` draw on any device (`marketing.css:341-431`) | Wrap them in `@media (hover: hover) and (pointer: fine)` | No sticky sweeps after a tap |
| `.mk-link` underline draws over 500 ms | 300 ms | Hover happens tens of times per visit, so keep it short |
| `Reveal`: 0.9 s opacity, 1.1 s rise of 28 px, on 30 elements (`marketing.css:437-446`) | 600 ms, 16 px, on 12 or fewer focal elements (Plan 05 Slice 9) | Pacing without making the reader wait for every paragraph |
| Ambient light loop (17 s, paused off-screen) | **Keep** | Material light on glass, paused when not visible; Plan 03 §6 allows it |
| Hero line rise, Seal draw, specimen entrance, folder scrub | **Keep** | Explanatory, happen once, already have reduced-motion paths |

---

## 3. Tokens (prerequisite **M0**)

Plan 03 §3 tokens go into `globals.css`, plus one TypeScript export that replaces the five copied `EASE` constants (Plan 05 PT-18). The one change from Plan 03 is the exit curve (see §5).

```css
:root {
  --motion-duration-instant: 100ms;
  --motion-duration-quick: 160ms;
  --motion-duration-standard: 240ms;
  --motion-duration-deliberate: 360ms;
  --motion-duration-focal: 700ms;

  --motion-ease-enter: cubic-bezier(0.16, 1, 0.3, 1);   /* arrivals, and exits at a shorter duration */
  --motion-ease-move: cubic-bezier(0.77, 0, 0.175, 1);  /* on-screen movement: halo, tab indicator */
  --motion-ease-sheet: cubic-bezier(0.32, 0.72, 0, 1);  /* drawer / sheet */
  --motion-ease-standard: cubic-bezier(0.2, 0, 0, 1);   /* colour and state */

  --motion-distance-nudge: 4px;
  --motion-distance-enter: 12px;
}
@media (prefers-reduced-motion: reduce) {
  :root {
    --motion-duration-standard: 100ms;
    --motion-duration-deliberate: 100ms;
    --motion-duration-focal: 150ms;
    --motion-distance-nudge: 0px;
    --motion-distance-enter: 0px;
  }
}
```

```ts
// src/lib/motion.ts: for Motion on the landing page only
export const ease = {
  enter: [0.16, 1, 0.3, 1],
  move: [0.77, 0, 0.175, 1],
  standard: [0.2, 0, 0, 1],
} as const;
```

Also in M0:
- `tailwind.config.ts`: `future: { hoverOnlyWhenSupported: true }`, plus `transitionTimingFunction` and `transitionDuration` entries that point at the variables, so components write `duration-standard ease-enter`.
- **Test:** a reduced-motion Playwright snapshot or a manual DevTools emulation check. `npm test` covers that `lib/motion.ts` is the only `EASE` source (grep in CI).

---

## 4. Components to build now

Each row answers four questions: how often it is seen, why it moves, which properties move, and what happens under reduced motion. "Ships with" names the Plan 05 slice whose markup the component needs.

| ID | Component | Frequency → purpose | Motion (enter / exit) | Reduced motion | Tech | Ships with |
|:---:|:---|:---|:---|:---|:---|:---:|
| M0 | Motion tokens | — | §3 | built in | CSS vars + `lib/motion.ts` | Slice 6 |
| M1 | Press feedback (`.press`) | Every tap → feedback | `scale(0.97)` over 100 ms on `:active`; release 160 ms `ease-enter` | keep (scale is under 3%) `[VERIFY with Plan 03 rule 5]` | CSS utility | Slice 7 |
| M2 | Dialog (report detail) | Occasional → prevents a jarring appearance | `opacity 0 → 1`, `scale(0.96) → 1`, centred origin, 240 ms enter / 180 ms exit; backdrop opacity on the same timing | opacity only, 100 ms | `dialog[open]` + `@starting-style` + `transition-behavior: allow-discrete` | Slice 4 |
| M3 | Sheet (receipt drawer) | Occasional → spatial: it comes from the edge it belongs to | `translateX(100%) → 0` at 360 ms `ease-sheet`; exit 240 ms. Below `sm`: `translateY(100%)` bottom sheet | crossfade, 100 ms | same as M2 | Slice 4 |
| M4 | Toast | Few per session → confirms a consent action | `translateY(8px)` + opacity, 240 ms; exit 160 ms; stacked; 6 s or more, paused on hover, focus or hidden tab | opacity | **Sonner** (Plan 03 §7) `[VERIFY maintenance]`, or the hand-built region if no dependency is wanted | Slice 2 |
| M5 | Tabs indicator + panel | Several per session → shows where you went | Underline element: `translateX` + `scaleX` from the active tab's offset and width, 220 ms `ease-move`; panel opacity crossfade 150 ms with no movement | indicator jumps; crossfade stays | CSS transform, measured once per resize | Slice 7 |
| M6 | Chart: first draw | **Once per session** → explains the trend | Line `stroke-dashoffset` 1 → 0 at 700 ms `ease-enter`; target band fades in first (160 ms) | static | CSS on the SVG path, gated by a `sessionStorage` flag | Slice 5 |
| M6 | Chart: select point | Several per visit → spatial continuity | Halo `transform` to the new point, 240 ms `ease-move`; headline value **swaps instantly** (no number roll) | halo jumps | CSS | Slice 5 |
| M7 | List insert (reports, audit timeline) | Rare → the list doesn't jump; the new item is findable | Row wrapper `grid-template-rows: 0fr → 1fr` + opacity, 240 ms; one-time `sage` tint fading over 1.2 s | no height animation; tint shown for 2 s, then removed | CSS + `@starting-style` | after Slices 2 & 3 |
| M8 | Consent state change | Rare, high-stakes → shows the state change | Confirm swap: crossfade + `blur(2px)` over 160 ms. Revoked: avatar `filter: grayscale(1)` and status text crossfade, 360 ms | crossfade only | CSS | Slice 2 |
| M9 | `CopyButton` (receipt hashes) | Occasional → confirms the copy | Icon copy → check: crossfade + `blur(2px)` + `scale(0.9 → 1)` over 160 ms; reverts after 1.5 s; announced "Copied" | crossfade | CSS + `navigator.clipboard` | Slice 4 |
| M10 | Landing timing fixes | — | Every "After" in §2.2 | already present, keep | CSS / Motion | Slice 9 |
| M11 | Privacy helix (landing, `PrivacyLedger`) | Once per visit into view, and on mouse hover → explains the two-strand idea: the ledger's fingerprint (grey) paired with the vault's record (verdigris) | Canvas 2D: turns ~4 s on entering view, then rests; bends toward a mouse; depth by size, opacity and pre-blurred sprites. No scroll boost, no label, no loop off-screen | one still frame | `lib/helix.ts` + `HelixBand.tsx`; adapted from the handoff in `docs/reference/design-handoffs/dna-helix/` | 19 Nov 2026 |

### 4.1 Reference: dialog and sheet in CSS only (M2/M3)

```css
dialog.mc-dialog {
  opacity: 1;
  transform: scale(1);
  transition:
    opacity var(--motion-duration-standard) var(--motion-ease-enter),
    transform var(--motion-duration-standard) var(--motion-ease-enter),
    overlay var(--motion-duration-standard) allow-discrete,
    display var(--motion-duration-standard) allow-discrete;
  @starting-style { opacity: 0; transform: scale(0.96); }
}
dialog.mc-dialog:not([open]) {           /* exit: shorter, same ease-out curve */
  opacity: 0;
  transform: scale(0.98);
  transition-duration: 180ms;
}
dialog.mc-dialog::backdrop {
  background: rgb(var(--color-ink-rgb) / 0.3);
  transition: background-color var(--motion-duration-standard), overlay var(--motion-duration-standard) allow-discrete, display var(--motion-duration-standard) allow-discrete;
  @starting-style { background: rgb(var(--color-ink-rgb) / 0); }
}

dialog.mc-sheet { transform: translateX(0); transition-timing-function: var(--motion-ease-sheet); transition-duration: var(--motion-duration-deliberate);
  @starting-style { transform: translateX(100%); } }
dialog.mc-sheet:not([open]) { transform: translateX(100%); transition-duration: var(--motion-duration-standard); }
@media (prefers-reduced-motion: reduce) {
  dialog.mc-dialog, dialog.mc-sheet { transform: none !important; }
}
```

Browsers without `@starting-style` or `allow-discrete` open and close instantly, which is an acceptable fallback `[VERIFY support matrix at build time]`. Focus moves on `showModal()`, so it never waits for the animation, as Plan 03 §5.1 requires.

### 4.2 Reference: tab indicator (M5)

The indicator is one `aria-hidden` `<span>` under the tab row. On tab change and on resize (a `ResizeObserver` on the nav), read the active tab's `offsetLeft` and `offsetWidth` once, then set `style.transform = translateX(${left}px) scaleX(${width / 100})` on a 100 px-wide bar with `transform-origin: left`. Write to `transform` directly, never to an inherited CSS variable, so no restyle cascades.

---

## 5. Deliberate departures from Plan 03

| Plan 03 says | This plan does | Reason |
|:---|:---|:---|
| `--motion-ease-exit: cubic-bezier(0.4, 0, 1, 1)` | Exits use `ease-enter` at about 70% of the duration | An ease-in curve starts slowly at the exact moment the user is watching; a shorter ease-out exit is both faster and calmer |
| Headline value rolls with **NumberFlow** | Instant swap | A clinical number is functional data; rolling digits add a moment where the wrong number is on screen. One less dependency |
| Tab indicator via Motion `layoutId` | CSS transform | Layout animations run on the main thread and drop frames during route loads; the dashboard needs no Motion JS at all |
| Report list insert via Motion `layout` | CSS `grid-template-rows` + `@starting-style` | Same result, 0 KB, no measuring |
| Global reduced-motion kill kept as a safety net | Narrowed to animations and transforms (Plan 05 Slice 6) | Colour and opacity crossfades are what Plan 03 rule 6 asks reduced-motion users to keep |

Once these are accepted, fold them back into Plan 03 §3 and §5 in the same commit as M0.

## 6. Deferred: needs real events

| Plan 03 item | Blocked on | Prepare now |
|:---|:---|:---|
| **The Seal** `VerificationSequence` (§4) | A real file hash plus a registry read (`DocumentRegistry.sol`, viem) | Move `SealState` from `components/marketing` to `components/seal/` so the dashboard can reuse it |
| Upload `Steps` (§5.2) | SSE from `/documents/{id}/events` | Nothing; Slice 3 removes the fake stages |
| `ExtractionReviewTable`, review-row accept/correct | AI Plan 01 extraction | — |
| Trajectory "new point draws" | Verified observations entering the chart | M6's draw keyframe will be reused |
| Assistant sentences, `UrgencyCard` | AI Plan 04 | `UrgencyCard` stays at 0 ms; there is nothing to build for it |
| Row → detail shared element (`<ViewTransition>`) | Next's experimental flag (Plan 03 task 3.8) | — |
| Mobile sheet drag-to-dismiss | M3 shipping as a bottom sheet first | Use a velocity threshold of about 0.11 px/ms, not distance only; pointer capture; ignore a second touch |
| Skeletons | Real loading states | — |

## 7. Build order

1. **M0**, with Plan 05 Slice 6.
2. **M2, M3, M9**, with Slice 4.
3. **M4, M8**, with Slice 2.
4. **M6**, with Slice 5.
5. **M5, M1**, with Slice 7.
6. **M7**, after Slices 2 and 3.
7. **M10**, with Slice 9. It is landing-only, so it can run in parallel.

Each pair is one commit. Motion never lands ahead of the markup it animates.

**Rough effort:** about 2 days on top of Plan 05 `[ASSUMPTION]`.

## 8. Checks for every motion change

- **Frequency check:** nothing animates on a keyboard-repeated action except the tamper test's immediate character flip.
- **Slow-motion review:** the DevTools Animations panel at 10%. Look for overlapping states, a wrong transform origin, and unsynced properties.
- **Reduced motion:** emulate it in DevTools. No spatial movement; every state is still reachable and visible.
- **Interrupt:** open and close the drawer quickly, switch tabs quickly, select chart points quickly. Nothing sticks or jumps.
- **Budget:** `grep -r "motion/react" src/app/dashboard src/components/*.tsx` returns nothing. Dashboard motion JS = 0 KB.
- **Performance:** DevTools at 4× CPU throttle. Landing scroll at 55 fps or better, and no `box-shadow` or `filter` animated per frame outside M8/M9's 160 ms crossfades.
- **Honesty:** no `setTimeout` in any progress, verification or upload component (Plan 03 §8).
