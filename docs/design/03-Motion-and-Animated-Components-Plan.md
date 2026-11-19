# Design Plan 03 — Motion & Animated Components

> **Version:** 1.0 · **Date:** 18 November 2026 · **Status:** Proposed
> **Based on:** [Design Research 01](./01-UI-Design-Systems-Research.md) decisions D6–D8 · Impeccable animate reference (`.agents/skills/impeccable/reference/animate.md`)
> **Constraint from [PRODUCT.md](../../PRODUCT.md#accessibility--inclusion):** *"zero gratuitous animation; immediate state feedback with `prefers-reduced-motion` compliance"*

---

## 1. Motion Thesis

> **Motion in MediChain explains what the system just did with your record — and is otherwise still.**

| Element of the thesis | MediChain answer |
|:---|:---|
| **Focal moment** (one authored sequence) | **The Seal** — independent browser verification of a report: fingerprint computed → public registry read → seal settles. It is the product's proof made visible. |
| **Continuity** | Report row → report detail; detail → receipt drawer; chart point → value; consent card → revoked state |
| **Feedback** | Upload pipeline stages, value confirmed, value corrected, access granted/revoked, copied to clipboard |
| **Budget** | ≤ 15 KB gz motion JS on app routes; transform/opacity/clip-path only on hot paths; nothing loops on the dashboard |

**Two registers (borrowed from IBM Carbon's productive/expressive split):**

- **Productive** (99% of motion): 100–300 ms, decelerating, no overshoot. Patients should barely notice it.
- **Expressive** (only the Seal, and the landing page's single focal sequence): up to 700 ms, carefully choreographed, *driven by real events*.

---

## 2. Principles

1. **Real events only.** Progress and stage animations are driven by actual pipeline events (SSE from `/documents/{id}/events`, streaming hash progress, RPC responses). **No artificial delays** to "feel secure" — the prototype's `setTimeout` timers are labelled simulations and must be removed (Design 02 audit A8).
2. **Calm, not celebratory.** No confetti, bounce, shake, pulse loops or sparkles. Health events are not achievements.
3. **Errors don't shake.** Mismatch and failure states appear with the same calm timing as success; urgency is carried by words, icon and colour.
4. **Exit faster than enter** (≈ 70% of entry duration).
5. **Hover never moves the target** — children animate, not the hit area.
6. **Reduced motion is designed, not disabled:** spatial movement → crossfade; durations → ≤ 100 ms; state colour changes remain.
7. **Interruptible:** any animation can be interrupted by a new state without jumping (Motion springs / WAAPI `commitStyles`).
8. **Default visible:** content is visible without JS; animations enhance from the final state, so a failed script never hides content.

---

## 3. Motion Tokens

Generated from `motion.tokens.json` (DTCG) alongside colour tokens ([Design 02 §3.4](./02-Design-System-v2-Implementation-Plan.md#34-non-colour-tokens)).

```css
:root {
  /* Durations */
  --motion-duration-instant: 100ms;   /* press, toggle, focus ring */
  --motion-duration-quick: 160ms;     /* hover tint, chip state, tooltip */
  --motion-duration-standard: 240ms;  /* row expand, tab change, toast enter */
  --motion-duration-deliberate: 360ms;/* drawer/dialog enter, list→detail */
  --motion-duration-focal: 700ms;     /* the Seal settle only */

  /* Easing */
  --motion-ease-standard: cubic-bezier(0.2, 0, 0, 1);    /* state changes */
  --motion-ease-enter: cubic-bezier(0.16, 1, 0.3, 1);    /* confident arrival */
  /* v1.1 (19 Nov 2026): no ease-in exit token. Exits use --motion-ease-enter at ~70% duration;
     added --motion-ease-move (0.77,0,0.175,1) and --motion-ease-sheet (0.32,0.72,0,1). See Plan 06 §5. */

  /* Distances */
  --motion-distance-nudge: 4px;
  --motion-distance-enter: 12px;
  --motion-distance-sheet: 100%;
}

@media (prefers-reduced-motion: reduce) {
  :root {
    --motion-duration-quick: 1ms;
    --motion-duration-standard: 100ms;   /* opacity-only crossfades remain */
    --motion-duration-deliberate: 100ms;
    --motion-duration-focal: 150ms;
    --motion-distance-nudge: 0px;
    --motion-distance-enter: 0px;
  }
}
```

```ts
// design/generated/motion.ts — for Motion for React
export const spring = {
  sheet:  { type: "spring", stiffness: 420, damping: 40, mass: 1 },   // ζ ≈ 0.98, no visible overshoot
  layout: { type: "spring", stiffness: 500, damping: 45, mass: 1 },
} as const;
export const ease = { enter: [0.16, 1, 0.3, 1], exit: [0.4, 0, 1, 1], standard: [0.2, 0, 0, 1] } as const;
```

> The global `prefers-reduced-motion` rule in `globals.css` (`animation-duration: 0.01ms !important`) is kept as a safety net, but components should use the tokens so reduced-motion users still get meaningful crossfades rather than abrupt jumps.

---

## 4. The Focal Moment — "The Seal"

Used in: receipt drawer "Verify now", doctor report view, public verifier page, landing `LiveVerifierDemo`.

### 4.1 Storyboard (event-driven)

| Phase | Trigger (real event) | What moves | Timing | Reduced motion |
|:---|:---|:---|:---|:---|
| 0. Idle | — | Outline seal (hairline circle), label "Check this report" | — | same |
| 1. Fingerprinting | `crypto.subtle.digest` streaming chunks | Circular progress stroke draws proportionally to **bytes hashed** (`stroke-dashoffset`) | Continuous with real progress; min. 200 ms visible to avoid flash | Static ring + "Checking…" text with percentage |
| 2. Reading public registry | viem `readContract` started → resolved | Ring holds; label crossfades "Reading the public record…" | ≤ 160 ms crossfade | Text change only |
| 3a. Match | commitment found & equal | Ring closes; inner check **draws** (path length 300 ms), seal fill tints from transparent → `trust.tint` with a **radial ink-spread** (`clip-path: circle(0% → 75%)`) | 700 ms total, `ease-enter` | 150 ms crossfade to final seal |
| 3b. Mismatch | commitment absent / different | Ring **stops** (no shake); a calm vermilion rule slides under the label; details disclosure opens: expected vs computed fingerprint | 360 ms | Crossfade |
| 3c. Pending | not yet anchored | Dashed ring, "Being sealed" | 240 ms | Crossfade |
| 4. Settled | — | Static; `aria-live="polite"` announces result sentence once | — | same |

### 4.2 Implementation

- SVG + CSS custom properties for stroke progress; **Motion** only for the presence transition between phases (`AnimatePresence mode="wait"`).
- Progress comes from a streaming hasher (chunked `ReadableStream` → incremental SHA-256 via a small WASM/JS implementation, because `crypto.subtle.digest` is not incremental) `[ASSUMPTION — benchmark; fall back to single-shot digest with indeterminate ring]`.
- Announcements: one polite live-region sentence per terminal state ("Verified. This report matches the copy City Diagnostics sealed on 4 Sep 2026."). No announcements for intermediate frames.

---

## 5. Component Motion Specifications

### 5.1 Global/primitives

| Component | Trigger | Properties | Duration / easing | Reduced motion | Notes |
|:---|:---|:---|:---|:---|:---|
| Button | press | `scale(0.98)` on inner label wrapper, bg colour | instant / standard | colour only | Hit area never scales |
| Focus ring | focus-visible | outline-offset 0 → 2px, opacity | instant | same | Never animate outline colour away |
| Tabs | change | Underline indicator slides (`layoutId`); panel crossfade | standard | crossfade only | — |
| Dialog | open/close | Scrim opacity; panel `translateY(12px)→0` + opacity | deliberate enter / 250 ms exit | opacity only | Focus moves after enter starts (not after it ends) |
| Sheet (drawer) | open/close | `translateX(100%)→0` desktop, `translateY(100%)→0` mobile; spring `sheet` | ≈ 360 ms | crossfade | Drag-to-dismiss on mobile (velocity threshold) |
| Toast (Sonner) | enter/exit | `translateY(8px)→0` + opacity; stack reflow | standard / quick | opacity | Auto-dismiss ≥ 6 s; pauses on hover/focus; never for errors needing action |
| Disclosure | toggle | Height via `grid-template-rows: 0fr → 1fr`; chevron rotate 90° | standard | instant height, chevron static | No JS height measuring |
| Skeleton | loading | Static blocks + opacity 0.6 ↔ 1 (1.2 s, max 3 cycles then static) | — | static | Never a shimmer gradient |
| Tooltip | hover/focus | opacity + `translateY(2px)` with 300 ms hover-intent delay on enter only | quick | opacity | — |

### 5.2 Domain components

| Component | Trigger | Motion | Duration | Reduced motion |
|:---|:---|:---|:---|:---|
| **TrajectoryChart** — first render | Mount, **once per session** | Line draws left → right (`stroke-dashoffset`); range band fades in first | 700 ms (expressive allowance) | Static |
| TrajectoryChart — select point | Click/arrow key | Halo glides (CSS transform, `ease-move`); headline value **swaps instantly** (v1.1: NumberFlow dropped, a rolling clinical number briefly shows wrong values; Plan 06 §5) | standard | Halo jumps |
| TrajectoryChart — new report added | New observation | New segment draws from previous point; previous "latest" marker relaxes | deliberate | Static |
| **RangeBar** | Mount / value change | Marker slides along bar; band static | standard | Static |
| **SignificanceLine** | Data ready | Opacity in after the value settles (sequenced after NumberFlow) | quick | same |
| **SealBadge v2** (list) | Level change (e.g. 1 → 3 when anchoring completes) | Icon crossfade + label crossfade; no scale | standard | crossfade |
| **ReportList** | New report | New row height-expands from 0 (`layout`), background flashes `trust.tint` → transparent once | deliberate + 1.2 s tint fade | No height animation; tint stays 2 s then removed |
| Report row → detail | Open | Title shares element (`layoutId` or `<ViewTransition name>`), dialog enters | deliberate | Dialog crossfade |
| **ExtractionReviewTable** | Candidates stream in | Rows appear in reading order, opacity only, max total stagger 150 ms | quick per row | Instant |
| ReviewRow — accept/correct | Action | Reason chip collapses; row tint fades; focus moves to next row needing review | standard | Instant |
| **Upload stages** (`Steps`) | SSE stage events | Each completed step: check icon draws (200 ms), connector fills | quick / standard | Instant checks |
| **ConsentPersonCard** — revoke | Confirmed revoke | Avatar desaturates (filter grayscale 0 → 1), status text crossfades "Access stopped just now", revoke button replaced by quiet "Share again" | deliberate | Crossfade |
| **ActivityTimeline** | New event / anomaly alert | Item inserts at top with `layout`; alert has a static amber left rule (no pulse) | standard | Instant |
| **Assistant answer** | Verified sentence event | Each sentence fades in (opacity 0 → 1, `translateY(4px)`); citation chips appear with the sentence | quick | Opacity only |
| Assistant status | Tool progress | Single status line crossfades ("Checking your HbA1c results…") | quick | Text swap |
| **UrgencyCard** | Red flag | Appears **instantly** (no entrance animation — urgency must not wait) | 0 ms | same |
| Copy-to-clipboard (hashes) | Click | Icon swaps to check for 1.5 s, toast optional | instant | same |
| CitationChip → SourceCropViewer | Click | Crop panel opens; highlight box draws its outline (`stroke-dashoffset`) once around the source region | deliberate | Static highlight |

### 5.3 Capture-quality coaching (mobile camera, AI Plan 01 DI-1)

- Live overlay shows document-edge quad; when quality checks pass, quad stroke changes hairline → verdigris (quick). Text hint changes ("Hold steady", "Move away from the light"). **No haptic buzzing loops**; one light haptic on capture where supported.

---

## 6. Landing Page (Persuade Mode)

> **v1.1 (18 Nov 2026) — as built** in `frontend/src/app/(marketing)` and `frontend/src/components/marketing`. Persuade mode lets motion carry more of the voice than the patient app, but every effect below still explains the product; nothing loops for decoration on the content itself.

| Moment | What moves | Why it earns its place | Reduced motion |
|:---|:---|:---|:---|
| Hero headline | Line-by-line mask rise (CSS, before hydration) | Establishes the editorial voice | Static |
| Hero photograph | Settle (scale 1.07 → 1), ink curtain lift, gentle parallax (≤ 16%) | Depth; the still life "comes into focus" | Static |
| Ambient studio light | Slow drift across the glassware (17 s, paused off-screen) | Material, not decoration: light on glass | Off |
| **The Seal** (hero specimen label) | Label enters, ring draws, ink spreads, check draws | The product's proof made visible — real SHA-256 shown | Final state |
| Folder → record | Scroll-scrubbed: scattered slips settle into a dated, sealed timeline | Tells the core story: chaos → order → proof | Ordered state |
| How it works | Pinned panel changes state per step | Shows each mechanism next to its explanation | Crossfade only |
| Tamper test | Real hashing; changed fingerprint characters flip; seal breaks / re-forms | Lets the visitor *verify* rather than believe | Instant |
| Closing photograph | Subtle parallax (±7%) | Continuity with the hero shoot | Static |
| Scroll reveals | Opacity + 28 px rise on headings and blocks, content visible without JS | Pacing | Opacity only |
| Privacy helix | Two strands (ledger grey, vault verdigris) turn for ~4 s when the section enters view, then rest; a mouse bends them (Plan 06, M11) | Shows that the public fingerprint and the private record are paired, never merged | One still frame |

**Still banned on the landing page:** marquee logo walls, animated gradients, typing headlines, floating particles, cursor followers, tilt cards, confetti. The earlier "no parallax hero" rule is relaxed to *subtle* parallax on photography only — never on text or controls.

---

## 7. Technology Choices

| Need | Choice | Why |
|:---|:---|:---|
| Hover/focus/colour, simple enter/exit | CSS transitions + tokens | 0 KB, compositor-friendly |
| Presence (mount/unmount), layout changes, springs, shared elements | **Motion for React** with `LazyMotion` + `domAnimation` and the `m` component | ≈ 4.6 KB initial `[FACT: secondary]`; interruptible springs |
| Route/list → detail continuity | React `<ViewTransition>` behind Next's `experimental.viewTransition` flag, falling back to Motion `layoutId` | Native, but Next integration is still experimental `[FACT]` |
| Animated numerals | *None* (v1.1) | Clinical values swap instantly; see §5.2 |
| Toasts | **Sonner** | Accessible stack, pause-on-hover `[VERIFY maintenance]` |
| Mobile sheet drag | Base UI/Radix Dialog + Motion drag (Vaul only if actively maintained `[VERIFY]`) | Avoid unmaintained deps |
| Not used in app | GSAP, Lottie, Rive, AutoAnimate, any animated-collection "effects" | Weight or tone mismatch ([Research §6](./01-UI-Design-Systems-Research.md#6-motion--animated-component-libraries)) |

### 7.1 Reference implementation — reduced-motion-aware presence

```tsx
"use client";
import { LazyMotion, domAnimation, m, AnimatePresence, useReducedMotion } from "motion/react";
import { ease } from "@/design/generated/motion";

export function FadeRise({ show, children }: { show: boolean; children: React.ReactNode }) {
  const reduce = useReducedMotion();
  const offset = reduce ? 0 : 12;
  return (
    <LazyMotion features={domAnimation} strict>
      <AnimatePresence initial={false}>
        {show && (
          <m.div
            initial={{ opacity: 0, y: offset }}
            animate={{ opacity: 1, y: 0, transition: { duration: reduce ? 0.1 : 0.24, ease: ease.enter } }}
            exit={{ opacity: 0, y: offset / 2, transition: { duration: reduce ? 0.1 : 0.17, ease: ease.exit } }}
          >
            {children}
          </m.div>
        )}
      </AnimatePresence>
    </LazyMotion>
  );
}
```

---

## 8. Performance & Testing

| Check | How | Pass criteria |
|:---|:---|:---|
| Bundle | `next build` analyzer | Motion + NumberFlow ≤ 15 KB gz on dashboard |
| Frame rate | Chrome DevTools performance on mid-range Android (4× CPU throttle) | No long tasks > 50 ms during Seal or drawer; ≥ 55 fps |
| Layout stability | Lighthouse / Web Vitals | CLS ≤ 0.05; no animation of `width/height/top/left` on hot paths |
| Reduced motion | Playwright `page.emulateMedia({ reducedMotion: 'reduce' })` | Snapshots show crossfade-only end states; no spatial movement |
| Determinism in tests | `data-motion="off"` attribute on `<html>` in test env sets all durations to 0 | Stable screenshots |
| Honesty | Code review checklist + grep in CI for `setTimeout` inside progress/verification components | No artificial delays outside `/demo` routes |
| Interruption | Storybook interaction tests: open/close drawer rapidly; switch chart points quickly | No stuck states, no jumps |

---

## 9. Work Breakdown

| # | Task | Est. | Depends |
|:---|:---|:---:|:---|
| 3.1 | Motion tokens (DTCG) → CSS + TS; reduced-motion overrides | 0.5 d | Design 02 §4.1 |
| 3.2 | Add Motion (LazyMotion) + NumberFlow + Sonner; wire `FadeRise`, `Presence`, `layout` helpers | 1 d | 3.1 |
| 3.3 | Primitives motion (Dialog, Sheet, Tabs, Toast, Disclosure, Skeleton) | 1.5 d | Design 02 9.6 |
| 3.4 | **The Seal** (`VerificationSequence`) with streaming hash progress | 2.5 d | AI Plan 05, verifier lib |
| 3.5 | TrajectoryChart draw/select/new-point + NumberFlow headline | 1.5 d | Design 02 9.9 |
| 3.6 | Upload `Steps` driven by SSE (remove timers) | 1 d | AI Plan 01 SSE |
| 3.7 | Review table, consent revoke, activity timeline, assistant sentence motion | 2 d | Respective features |
| 3.8 | ViewTransition experiment behind flag (row → detail) | 1 d | Next 16 upgrade |
| 3.9 | Landing `LiveVerifierDemo` → Seal storyboard; remove fake 400 ms delay | 0.5 d | 3.4 |
| 3.10 | Performance + reduced-motion test suite | 1.5 d | 3.3–3.9 |

---

## 10. Definition of Done

- [ ] Every animation in the codebase maps to a row in §5 (or is removed).
- [ ] No timers simulate progress outside clearly labelled demo routes.
- [ ] Reduced-motion snapshots pass for all key flows; urgency content appears with zero delay.
- [ ] Motion JS budget and frame-rate targets met on a mid-range Android device.
- [ ] The Seal is reviewed with 5 patients for comprehension: ≥ 4/5 correctly explain "what the check proves".
