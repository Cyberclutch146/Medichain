---
name: MediChain AI Design System
description: A user-first, calm clinical interface for provably authentic health records
colors:
  paper: "#F6F4EE"
  surface: "#FFFFFF"
  rule: "#E5E7EB"
  rule-strong: "#878E9B"
  ink: "#111827"
  muted: "#5F6673"
  verdigris: "#1F7A6D"
  verdigris-hover: "#186358"
  sage: "#DDE8E2"
  amber: "#B45309"
  vermilion: "#B91C1C"
  ai-provenance: "#2B5FA8"
typography:
  display:
    fontFamily: "Inter, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif"
    fontSize: "2rem"
    fontWeight: 600
    lineHeight: 1.25
    letterSpacing: "-0.02em"
  heading:
    fontFamily: "Inter, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif"
    fontSize: "1.25rem"
    fontWeight: 600
    lineHeight: 1.35
    letterSpacing: "-0.01em"
  body:
    fontFamily: "Inter, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif"
    fontSize: "1rem"
    fontWeight: 400
    lineHeight: 1.55
    letterSpacing: "0em"
  data:
    fontFamily: "Inter, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, monospace"
    fontSize: "0.9375rem"
    fontWeight: 500
    lineHeight: 1.4
    letterSpacing: "-0.01em"
  caption:
    fontFamily: "Inter, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif"
    fontSize: "0.8125rem"
    fontWeight: 500
    lineHeight: 1.45
    letterSpacing: "0em"
rounded:
  sm: "6px"
  md: "10px"
  lg: "16px"
  full: "9999px"
spacing:
  xs: "4px"
  sm: "8px"
  md: "16px"
  lg: "24px"
  xl: "32px"
  xxl: "48px"
components:
  button-primary:
    backgroundColor: "{colors.verdigris}"
    textColor: "{colors.surface}"
    rounded: "{rounded.md}"
    padding: "10px 20px"
  button-primary-hover:
    backgroundColor: "{colors.verdigris-hover}"
  button-secondary:
    backgroundColor: "transparent"
    textColor: "{colors.ink}"
    rounded: "{rounded.md}"
    padding: "10px 18px"
  card-container:
    backgroundColor: "{colors.surface}"
    rounded: "{rounded.lg}"
    padding: "24px"
---

# MediChain AI Design System

> **Version 1.1 · 18 November 2026.** Source of truth for tokens and design gates. v1.1 corrects WCAG AA contrast failures found in a token contrast audit (18 Nov 2026), adds motion and AI-content rules, and introduces the trust ladder. **In code:** `muted` `#5F6673` applied 18 Nov 2026 (found by an axe-core audit after dashboard tints were fixed). **v1.3 (19 Nov 2026):** `vermilion` `#B91C1C`, `rule-strong` and Inter loading are now in code. In v2 these tokens will be generated from DTCG JSON and this front-matter regenerated.

## Overview

MediChain AI is a patient-first, calm clinical health intelligence instrument. It is built strictly under the **Impeccable** Operate mode and the **Hallmark** anti-slop quality gates. The product serves patients like Asha Sharma (44, managing Type-2 diabetes) by answering three fundamental human questions:
1. **"Am I getting better or worse?"**
2. **"Where do I put this new lab report?"**
3. **"Is my doctor seeing what they need to see?"**

All technical developer plumbing—such as SHA-256 hashes, salted Keccak-256 commitments, EVM transaction receipts, and LOINC codes—is preserved under the hood and viewable on-demand in a quiet slide-over drawer. The main canvas remains serene, uncluttered, and human.

## Colors

The palette is restrained, warm, and clinical without being sterile:
- **`--color-paper` (`#F6F4EE`):** Warm, matte, non-glare morning paper canvas. Avoids harsh digital blue/white glare.
- **`--color-surface` (`#FFFFFF`):** High-readability white container sheets with subtle 1px border.
- **`--color-rule` (`#E5E7EB`):** Subtle hairline borders (1px solid) providing clear structural division without heavy boxes. **Decorative only** (1.24:1) — never the sole boundary of a form control.
- **`--color-rule-strong` (`#878E9B`):** *(v1.1)* Borders of inputs, selects and other form controls (3.30:1 on surface, 3.00:1 on paper — meets WCAG 1.4.11).
- **`--color-ink` (`#111827`):** Deep charcoal ink for high-contrast, effortless legibility (17.7:1 on surface, 16.1:1 on paper — AAA).
- **`--color-muted` (`#5F6673`):** *(v1.1, was `#6B7280`, which measured 4.40:1 on paper and failed AA)* Soft slate for secondary metadata and timestamps — 5.78:1 on surface, 5.25:1 on paper, 4.60:1 on sage.
- **`--color-verdigris` (`#1F7A6D`):** The single authoritative trust accent. Represents confirmed verification and health trajectory. Used on < 5% of viewport area. Text on sage must use `verdigris-hover` (`#186358`, 5.64:1) instead — verdigris on sage is only 4.11:1.
- **`--color-sage` (`#DDE8E2`):** Soft organic tint for the verified badge and normal range indicators.
- **`--color-amber` (`#B45309`):** Clinical cautionary tone for values that need review (5.02:1 on surface, 4.57:1 on paper). *(v1.0 prose listed `#D97706`, which fails at 3.19:1 and never shipped.)*
- **`--color-vermilion` (`#B91C1C`):** *(v1.1, was `#DC2626`, 4.39:1 on paper)* Alert tone for out-of-range critical markers and mismatches — 6.47:1 on surface, 5.88:1 on paper.
- **`--color-ai-provenance` (`#2B5FA8`):** *(proposed)* Used **only** for the small provenance glyph on AI-generated content; counts toward the 5% accent budget. Never a background wash, gradient, or badge fill.

## Typography

Typography prioritizes clarity, calm authority, and rapid scanning:
- **v1.4: one stack for both surfaces** (landing page and patient app), loaded once by `next/font` in `frontend/src/app/fonts.ts` and applied by the `.mk` wrapper. It supersedes the Inter-only rule and the YAML front-matter's font entries.
- **Headings & clinical numerals:** Source Serif 4 (optical sizes), light weights (360–420) with negative tracking (`-0.015em` to `-0.03em`). Headings speak for themselves without uppercase eyebrow badges.
- **Interface & body:** IBM Plex Sans, 15–17px with line spacing 1.5 to 1.68.
- **Dates & fingerprints:** IBM Plex Mono, only for real dates, block numbers and hashes.
- **Numerical & Clinical Values:** Rendered with `font-variant-numeric: tabular-nums` (`mk-num`) to align decimals and dates across trends; HbA1c always to one decimal place (8.0, not 8).
- **Loading:** Hindi will use Noto Sans Devanagari with +0.15 line-height; other Indic scripts load only when selected.
- **Minimum size:** `caption` (13px) is the smallest UI text, including hashes in the receipt drawer — no `text-[11px]`.
- **Word Budget:** Under 80 words visible on screen at once. Headlines ≤ 7 words; descriptions ≤ 2 short sentences.

## Layout

- **Width & Containment:** Single centered column (max-width `768px` to `1024px`) with comfortable margins (`px-4 sm:px-8`).
- **Open Hierarchy:** Content is separated by open whitespace and subtle hairline rules (`--color-rule`).
- **No Card-in-Card Nesting:** One single container layer only. Child items are laid out as borderless rows or spaced list items, never cards nested inside cards.
- **No Confetti KPI Walls:** Exactly one hero figure (HbA1c trend) with an unhurried, gentle trajectory line. No walls of 4–6 equal colorful dials.

## Elevation & Depth

- **Shadows:** Natural, soft ambient light from above. Zero hard offset neobrutalist shadows (`4px 4px 0`) and zero decorative colored halos.
- **Layering:** Default sheet shadow is `0 1px 3px rgba(0, 0, 0, 0.05), 0 1px 2px rgba(0, 0, 0, 0.03)`, in code `shadow-sheet` (29 Nov 2026; replaces the large `0 40px 80px` floats). Only dialogs and the drawer lift further.
- **Sections:** in the patient app and doctor workspace every section is a ruled ledger block (`border-t border-ink`, serif heading, no icon). Only forms that stand alone (sign-in, onboarding, doctor access, family) sit on a sheet. Report rows switch layout by the list's own width (`row-wide`, a container query in `tailwind.config.ts`), not the window's.
- **Slide-over Drawer:** Elevated at `z-50` with a smooth backdrop scrim (`rgba(17, 24, 39, 0.3)`) to separate technical cryptography details from the primary patient view.

## Shapes

- **Corners:** Gentle, tactile rounding (`rounded-xl` for containers, `rounded-md` for buttons and badges, `rounded-full` for verified pills).
- **Hairlines:** Crisp 1px borders using `--color-rule` to define sheet edges without heavy strokes.
- **No Costumes:** No fake skeuomorphic pill blisters, no terminal prompts, and no geometric polygon masks.

## Components

1. **Top Bar / Navigation:** Quiet masthead with logo, user greeting, and clean switch between **Dashboard**, **Lab Reports**, and **Doctor Sharing**.
2. **Hero Trajectory:** The single biomarker that matters (HbA1c 7.4%, down from 8.6%) rendered with a quiet, smooth SVG curve and soft healthy range band (4.0% – 5.6%).
3. **Primary Action Dropzone:** Large, tactile, dashed-rule dropzone for new lab reports (`Drop a new lab report here to add to your records`). Exactly one primary action.
4. **Verified Report List:** Chronological list of reports featuring report name, date, provider, and a quiet **trust-ladder SealBadge** (v1.1): *Verified from {issuer}* · *Unchanged since you added it* · *Edited before upload?* · *Being sealed* · *Doesn't match the sealed copy*. The v1.0 `✓ Verified Authentic` badge is retired because it claimed origin for unsigned uploads ([trust ladder](./docs/ROADMAP.md#43-product-and-ui-rules)).
5. **Report Detail View:** Plain-English summary + 3 key biomarkers (HbA1c, Fasting Glucose, Serum Creatinine) with clear status tags (`Normal` / `Doctor Review`). Includes "View Cryptographic Receipt" link.
6. **Doctor Access & Peace of Mind:** Shows active doctor permission (`Dr. Arvind Rao, Fortis Healthcare`) with expiry and an immediate, 1-tap **"Revoke Access"** button.
7. **Slide-over Technical Receipt Drawer:** Accessible via the "View Cryptographic Receipt" button. Shows salted Keccak-256 hash, Polygon Amoy block timestamp, contract address, and on-chain verification seal.

## Motion

Motion explains what the system just did with your record — and is otherwise still. Planned motion work, including the Seal: [ROADMAP §5.6](./docs/ROADMAP.md#56-design-and-frontend).

| Token | Value | Use |
|:---|:---|:---|
| `--motion-duration-instant` | 100ms | Press, toggle, focus |
| `--motion-duration-quick` | 160ms | Hover tint, chip state |
| `--motion-duration-standard` | 240ms | Row expand, tab change, toast |
| `--motion-duration-deliberate` | 360ms | Drawer/dialog, list → detail |
| `--motion-duration-focal` | 700ms | **The Seal only** |
| `--motion-ease-enter` | `cubic-bezier(0.16, 1, 0.3, 1)` | Arrivals, and departures at ≈ 70% of the entry duration (v1.3: replaces the ease-in `--motion-ease-exit`) |
| `--motion-ease-move` | `cubic-bezier(0.77, 0, 0.175, 1)` | On-screen movement: chart halo, tab underline |
| `--motion-ease-sheet` | `cubic-bezier(0.32, 0.72, 0, 1)` | Drawer / sheet |
| `--motion-ease-standard` | `cubic-bezier(0.2, 0, 0, 1)` | State changes |

Defined in `frontend/src/app/globals.css` and exposed to Tailwind as `duration-{instant,quick,standard,deliberate}` and `ease-{enter,move,sheet,standard}`. The patient app's motion is CSS only (native `<dialog>` + `@starting-style`).

- **One focal moment:** *The Seal* — browser verification visualised from real hashing and chain-read events.
- **Real events only:** no `setTimeout` progress outside labelled demo routes.
- **No:** bounce, shake, confetti, shimmer, sparkles, pulse loops, parallax, typewriter text.
- **Reduced motion:** spatial movement becomes ≤ 100ms crossfades; urgency content appears with zero delay.

## AI-Generated Content

Rules for AI surfaces: [ROADMAP §4.3](./docs/ROADMAP.md#43-product-and-ui-rules).

- Every generated block carries a **provenance line** ("Written from 3 verified reports · Generated · About this").
- Every generated sentence has a **citation chip** that opens the source crop; text appears only after verification.
- Confidence is **verbal** ("Read clearly" / "Please check") — never a percentage on patient screens.
- AI is labelled, not decorated: no ✨ sparkle icons, no gradient "AI" badges, no robot avatars or persona names.
- Patient copy never uses evaluative health words (*better, worse, improving, risk, dangerous*).
- **Urgency card exception:** the emergency card header ("IMMEDIATE ACTION REQUIRED") may use uppercase, following the NHS care-card convention — the only permitted uppercase label in the product.

## Token Implementation Note (v1.2)

Shared colours are defined in `frontend/src/app/globals.css` as RGB channels (`--color-ink-rgb: 17 24 39`) with the plain `--color-*` variables derived from them, and Tailwind composes them as `rgb(var(--color-*-rgb) / <alpha-value>)`. This makes opacity modifiers work (`bg-ink/30`, `bg-sage/50`); before 18 Nov 2026 they silently generated nothing, so dashboard scrims and badge tints never rendered. Text placed on a tint must still meet 4.5:1 — use `vermilion` `#B91C1C` on vermilion tints and `amber-deep` `#92400E` on amber tints.

**v1.3 (19 Nov 2026):** every colour Tailwind knows is now a channel in `globals.css`, including the marketing extension (`paper-2`, `rule-warm`, `rule-strong`, `ink-950/900/800`, `mist`, `verdigris-bright`, `amber-deep/soft`, `vermilion-soft`); `marketing.css` reads the same variables, so no component carries raw hex. `vermilion` is `#B91C1C` in code (`vermilion-deep` is kept as an alias). Tailwind's `text-xs` is redefined to **13px**, the text floor, and `hover:` only applies on devices that can hover.

## Marketing Surface (v1.2)

The public landing page (`frontend/src/app/(marketing)`) introduced this editorial extension. **Since v1.4 the patient app (`/dashboard`) uses it too**: an ink masthead with the duotone photograph, paper and `paper-2` bands, 3px sheets, `mk-btn`/`mk-link` controls, and the CSS entrance classes; `dashboard/layout.tsx` imports `marketing.css`. The app's one dealt motion moment is the HbA1c line drawing and the latest result sealing.

- **Typography:** Source Serif 4 (optical sizes) for headlines and statements, IBM Plex Sans for explanation, IBM Plex Mono only for real fingerprints and dates — the blueprint's original stack, loaded with `next/font` and scoped to the marketing route group.
- **Ink bands:** dark sections use `ink-950` `#0B1416`, which is also the black point of the duotone photography, so photographs dissolve into the page. On ink: text `#F6F4EE` (17.0:1), secondary `mist` `#A7B0AC` (8.4:1), accent `verdigris-bright` `#7CC4B3` (9.2:1), mismatch `#F2998F` (8.6:1), caution `#E7B46B` (9.9:1).
- **Paper bands:** `paper` and `paper-2` `#EFEBE2` alternate for rhythm; small accent text on `paper-2` uses `verdigris-deep` `#186358` (5.95:1) because standard verdigris drops to 4.34:1 there. Mismatch red on paper is `#B91C1C`.
- **Photography:** one art-directed still life (laboratory glassware), toned in-house as a warm silver-print duotone. No stock people, no generic doctors. Credits in `frontend/src/assets/marketing/CREDITS.md`.
- **Buttons:** near-square (3px radius) with a fill sweep on hover; never pills. One light primary and one underlined text link per moment.
- **Motion:** the landing page may use Motion (LazyMotion) for its explanatory moments (hero line rise, the helix), each with a reduced-motion still state; no marquee, gradients, typing headlines, particles, tilt cards or confetti; parallax on photography only.
- **Helix motif (Privacy section only):** a canvas double helix in the gutter between "On the public ledger" and "Only in your encrypted vault", from the `md` breakpoint up. It is not a generic DNA decoration: the grey strand is the ledger, the verdigris strand the vault, and it carries no label or invented data. Colours come from the tokens at runtime.

## Do's and Don'ts

### Do
- Lead with what matters most to the patient: trajectory, report upload, and doctor sharing.
- Keep the language human, unhurried, and reassuring.
- Use tabular figures for all lab numbers and dates.
- Keep the interface completely functional on mobile and desktop without layout shifts.
- Keep the single verdigris accent under 5% of viewport coverage.

### Don't
- **NO Tracked Eyebrows:** Never add `POLYGON AMOY TESTNET` or `HEALTH RECORD VAULT` in tiny uppercase letters above headings.
- **NO Card-in-Card:** Never place a bordered card inside another bordered card.
- **NO KPI Confetti:** Never display a 2x3 or 2x2 grid of equal colorful stat boxes.
- **NO Developer Plumbing on Screen:** Never show raw 64-character hexadecimal hashes or gas fees on the main canvas.
- **NO Competing Buttons:** Never place two primary verdigris buttons side-by-side.
- **NO Fake Monospace:** Never apply `font-mono` to UI buttons, labels, or badges.
- **NO Gradient Text or Frosted Glass:** Never use multi-color text gradients or heavy blurred glass panels.
- **NO Fake Progress:** Never simulate pipeline or verification progress with timers in production surfaces.
- **NO Percent Confidence for Patients:** Use verbal review states and reasons instead.
- **NO Origin Over-Claims:** Never show "Verified" for a document whose issuer has not signed it — use the trust ladder.
- **NO Colour-Only Status:** Every state pairs an icon and text with its colour.

## Changelog

| Version | Date | Changes |
|:---|:---|:---|
| 1.4 | 19 Nov 2026 | One visual system (Plan 05, D-A): the patient app adopts the editorial stack and marketing surface; Inter retired; range bars in the report sheet; plain-language access log |
| 1.3 | 19 Nov 2026 | Code caught up with v1.1: `vermilion` `#B91C1C` and `rule-strong` in `globals.css`, Inter loaded via `next/font`, all colours as channels, 13px `text-xs`, motion tokens in code; exit easing changed to ease-out (Design Plan 06 §5) |
| 1.2 | 18 Nov 2026 | Marketing Surface section: editorial typography, ink-band tokens, photography and button rules for the rebuilt landing page |
| 1.1 | 18 Nov 2026 | Contrast fixes (`muted`, `vermilion`), new `rule-strong`, proposed `ai-provenance`, `caption` type style, font-loading rule, trust-ladder SealBadge, Motion and AI-Generated Content sections, new don'ts |
| 1.0 | 14 Nov 2026 | Initial system under Impeccable Operate mode and Hallmark gates |
