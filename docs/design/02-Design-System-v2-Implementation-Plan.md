# Design Plan 02 — Design System v2 Implementation Plan

> **Version:** 1.0 · **Date:** 18 November 2026 · **Status:** Proposed
> **Based on:** [Design Research 01](./01-UI-Design-Systems-Research.md) decisions D1–D5, D9
> **Source of truth after completion:** `frontend/src/design/tokens/*.tokens.json` → generated artefacts; [DESIGN.md](../../DESIGN.md) front-matter regenerated from tokens
> **Scope:** `frontend/` (Next.js App Router). Mobile (React Native) consumes the same token JSON later.

---

## 1. Goals

1. **One token source** that generates CSS variables, Tailwind v4 theme, TypeScript constants and DESIGN.md tables — ending the drift between README, Tech Spec, DESIGN.md and `globals.css`.
2. **WCAG 2.2 AA by construction** — every text/background pair used in components passes, verified in CI.
3. **Owned, accessible primitives** (shadcn/ui on Base UI) themed to the Dose/Coral material.
4. **Domain components** that encode MediChain's trust semantics (SealBadge v2, RangeBar, TrajectoryChart, SourceCropViewer, CitationChip, UrgencyCard…).
5. **India-ready**: Indic fonts, `lang`-aware typography, `en-IN` number/date formats, low-bandwidth budgets.

---

## 2. Current-State Audit (18 Nov 2026)

| # | Finding | Evidence | Severity |
|:---:|:---|:---|:---:|
| A1 | **Token drift across docs**: README/Tech Spec list IBM Plex + Source Serif, ink `#10222E`, vermilion `#B4421C`, seal blue `#2B5FA8`; DESIGN.md/globals.css use Inter, ink `#111827`, vermilion `#DC2626`, no seal blue | README §7.2, Tech Spec §3.3, DESIGN.md | High |
| A2 | **DESIGN.md internal inconsistency**: front-matter amber `#B45309`, prose amber `#D97706` (3.19:1 — fails) | DESIGN.md "Colors" | Medium |
| A3 | **Contrast failures on paper**: muted 4.40:1, vermilion 4.39:1; verdigris text on sage 4.11:1 | [Research §8](./01-UI-Design-Systems-Research.md#8-accessibility-audit-of-current-tokens) | High |
| A4 | **Form-control borders** use `rule` `#E5E7EB` (1.24:1) as the only boundary (search input) — fails WCAG 1.4.11 | `dashboard/page.tsx` search input | Medium |
| A5 | **Inter is never loaded** — declared in the font stack but no `next/font` import; users get system fonts, metrics vary by OS | `app/layout.tsx` | Medium |
| A6 | **`shadow-xs` is a no-op** in Tailwind v3.4 (exists only in v4) — used 7× on primary buttons | `page.tsx`, `DoctorAccessCard.tsx`, `ReportDetailModal.tsx`, `LandingHeader.tsx`, `LiveVerifierDemo.tsx` | Low |
| A7 | **`animate-fade-in` is undefined** — no keyframes in `tailwind.config.ts`; toast appears without transition | `dashboard/page.tsx:105` | Low |
| A8 | **Simulated progress uses timers** (`setTimeout` 1000 ms × 2 in `ReportDropzone`, 400 ms in `LiveVerifierDemo`) — acceptable for a prototype, must be replaced by real pipeline events | Components | Medium (honesty) |
| A9 | **Single "Verified Authentic" badge** for every report over-claims origin for unsigned uploads | `ReportList.tsx`, mock data | High (trust) |
| A10 | Sub-12px text (`text-[11px]`) used for hashes, metadata and chart labels | Several components | Low |
| A11 | No primitive library: dialogs/drawers hand-roll focus management | `ReportDetailModal.tsx`, `ReceiptDrawer.tsx` | Medium |
| A12 | ✅ **Fixed 18 Nov 2026.** Opacity utilities on shared colours (`bg-ink/30`, `bg-sage/50`, `bg-vermilion/10` … 25 classes) generated **no CSS**, because Tailwind 3 cannot add alpha to `var(--…)` colours — so modal/drawer scrims, the header surface and all badge tints were missing. Shared tokens are now RGB channel variables composed with `<alpha-value>`; badge text on the now-visible tints moved to `vermilion-deep` / `amber-deep` to keep ≥ 4.5:1 | `globals.css`, `tailwind.config.ts`, `ReportDetailModal.tsx`, `DoctorAccessCard.tsx` | High |

---

## 3. Token Architecture

### 3.1 Three tiers

```mermaid
flowchart LR
    P["Primitive tokens\n(ref.*)\nraw palette, scales"] --> S["Semantic tokens\n(sys.*)\nroles: text, surface, border, status"]
    S --> C["Component tokens\n(comp.*)\nseal, rangebar, button…"]
    S --> CSS["CSS custom properties"]
    C --> CSS
    CSS --> TW["Tailwind v4 @theme"]
    S --> TS["TS constants\n(charts, canvas, RN)"]
    S --> DOC["DESIGN.md tables\n(generated)"]
```

- Components may only use **semantic or component** tokens — never primitives (lint rule).
- Naming grammar (Atlassian/Primer-style): `color.text.default`, `color.text.subtle`, `color.surface.page`, `color.border.input`, `color.status.success.text`.

### 3.2 DTCG source example

```json
{
  "ref": {
    "color": {
      "paper":    { "$type": "color", "$value": "#F6F4EE" },
      "white":    { "$type": "color", "$value": "#FFFFFF" },
      "ink-900":  { "$type": "color", "$value": "#111827" },
      "slate-600":{ "$type": "color", "$value": "#5F6673" },
      "slate-400":{ "$type": "color", "$value": "#878E9B" },
      "gray-200": { "$type": "color", "$value": "#E5E7EB" },
      "verdigris-600": { "$type": "color", "$value": "#1F7A6D" },
      "verdigris-700": { "$type": "color", "$value": "#186358" },
      "sage-100": { "$type": "color", "$value": "#DDE8E2" },
      "amber-700":{ "$type": "color", "$value": "#B45309" },
      "red-700":  { "$type": "color", "$value": "#B91C1C" }
    }
  },
  "sys": {
    "color": {
      "surface": {
        "page":   { "$type": "color", "$value": "{ref.color.paper}" },
        "raised": { "$type": "color", "$value": "{ref.color.white}" }
      },
      "text": {
        "default": { "$type": "color", "$value": "{ref.color.ink-900}" },
        "subtle":  { "$type": "color", "$value": "{ref.color.slate-600}",
                     "$description": "Metadata. ≥ 4.6:1 on page, raised and sage." }
      },
      "border": {
        "hairline": { "$type": "color", "$value": "{ref.color.gray-200}", "$description": "Decorative dividers only" },
        "input":    { "$type": "color", "$value": "{ref.color.slate-400}", "$description": "Form-control boundaries, ≥ 3:1" }
      },
      "status": {
        "trust":   { "text": { "$type": "color", "$value": "{ref.color.verdigris-600}" },
                     "text-on-tint": { "$type": "color", "$value": "{ref.color.verdigris-700}" },
                     "tint": { "$type": "color", "$value": "{ref.color.sage-100}" } },
        "caution": { "text": { "$type": "color", "$value": "{ref.color.amber-700}" } },
        "critical":{ "text": { "$type": "color", "$value": "{ref.color.red-700}" } }
      }
    }
  }
}
```

### 3.3 v2 token values (semantic layer)

| Semantic token | Value | Replaces | Contrast (raised / page / sage) |
|:---|:---|:---|:---|
| `color.surface.page` | `#F6F4EE` | `--color-paper` | — |
| `color.surface.raised` | `#FFFFFF` | `--color-surface` | — |
| `color.text.default` | `#111827` | `--color-ink` | 17.74 / 16.13 / 14.12 |
| `color.text.subtle` | **`#5F6673`** | `--color-muted` `#6B7280` | 5.78 / 5.25 / 4.60 |
| `color.border.hairline` | `#E5E7EB` | `--color-rule` | decorative only |
| `color.border.input` | **`#878E9B`** | *(new)* | 3.30 / 3.00 / — |
| `color.status.trust.text` | `#1F7A6D` | `--color-verdigris` | 5.17 / 4.70 / ✗ |
| `color.status.trust.text-on-tint` | **`#186358`** | *(new — use on sage)* | 7.08 / 6.44 / 5.64 |
| `color.action.primary.bg` / `.hover` | `#1F7A6D` / `#186358` | verdigris / hover | white text 5.17 / 7.08 |
| `color.status.trust.tint` | `#DDE8E2` | `--color-sage` | — |
| `color.status.caution.text` | `#B45309` | `--color-amber` | 5.02 / 4.57 / ✗ |
| `color.status.critical.text` | **`#B91C1C`** | `--color-vermilion` `#DC2626` | 6.47 / 5.88 / — |
| `color.ai.provenance` *(proposed)* | `#2B5FA8` | Tech Spec "seal blue" | 6.35 / 5.78 / 5.06 — **glyph + provenance line only**, counts toward the 5% accent budget |

### 3.4 Non-colour tokens

| Group | Tokens |
|:---|:---|
| **Type scale** | `display 2rem/1.25/600/-0.02em`, `title 1.25rem/1.35/600/-0.01em`, `body 1rem/1.55/400`, `body-sm 0.875rem/1.5/400`, `caption 0.8125rem/1.45/500` (minimum UI size — replaces `11px`), `data 0.9375rem/1.4/500 tabular-nums`, `code 0.8125rem/1.5 mono` (hashes only) |
| **Indic line-height** | `lh.devanagari = +0.15` added to body/title when `:lang(hi)` |
| **Spacing** | 4 · 8 · 12 · 16 · 24 · 32 · 48 · 64 |
| **Radius** | `sm 6px`, `md 10px`, `lg 16px`, `full` |
| **Elevation** | `sheet: 0 1px 3px rgb(0 0 0 / .05), 0 1px 2px rgb(0 0 0 / .03)`; `overlay: 0 8px 30px rgb(17 24 39 / .12)`; `scrim: rgb(17 24 39 / .30)` |
| **Z-index** | `base 0`, `sticky 20`, `drawer 50`, `toast 60` |
| **Target size** | `target.min = 44px` (exceeds WCAG 2.2 2.5.8 minimum of 24px) |
| **Motion** | See [Design Plan 03 §3](./03-Motion-and-Animated-Components-Plan.md#3-motion-tokens) |

---

## 4. Build Pipeline & Tailwind v4 Migration

### 4.1 Token build

```
frontend/src/design/
├── tokens/
│   ├── ref.tokens.json
│   ├── sys.tokens.json
│   └── comp.tokens.json
├── style-dictionary.config.mjs   # Style Dictionary v5, DTCG 2025.10 input
└── generated/                    # committed build output (CI checks it is up to date)
    ├── tokens.css                # :root { --sys-color-text-default: … }
    ├── theme.css                 # @theme { --color-text: var(--sys-color-text-default); … }
    └── tokens.ts                 # typed constants for charts/canvas
```

`pnpm tokens:build` runs in `prebuild`; CI fails if `generated/` differs from a fresh build.

### 4.2 Tailwind 3.4 → 4 steps

1. Run the official upgrade tool on a branch; review diffs (it converts class names, not custom config) `[FACT]`.
2. Replace `@tailwind base/components/utilities` with `@import "tailwindcss";` and `@import "../design/generated/theme.css";`.
3. Move `tailwind.config.ts` colour/font extensions into generated `@theme` variables; delete the JS config.
4. Fix renamed utilities (`shadow-sm`→`shadow-xs`, etc.) — this also makes the existing `shadow-xs` usages (A6) meaningful.
5. Arbitrary variable syntax `bg-[--x]` → `bg-(--x)` where used.
6. Visual regression run (§8) on landing + dashboard; fix deltas.

### 4.3 Fonts (fixes A5)

```ts
// app/fonts.ts
import { Inter, Noto_Sans_Devanagari } from "next/font/google";
export const inter = Inter({ subsets: ["latin"], variable: "--font-sans", display: "swap" });
export const devanagari = Noto_Sans_Devanagari({ subsets: ["devanagari"], weight: ["400","500","600"],
  variable: "--font-devanagari", display: "swap" });
```

- `next/font` self-hosts files (no runtime Google request — good for privacy and 2G).
- Font stack for Hindi: `:lang(hi) { font-family: var(--font-devanagari), var(--font-sans), sans-serif; }`.
- Additional Indic scripts (Bengali, Tamil, Telugu…) load **only** when that language is selected (subsetted, `display: swap`).

---

## 5. Component Inventory

### 5.1 Primitives (shadcn/ui on Base UI, owned source in `components/ui/`)

| Primitive | Replaces | Notes |
|:---|:---|:---|
| `Button` (primary, secondary, quiet, destructive) | Inline Tailwind buttons | One primary per screen (lint warning if two `variant="primary"` siblings) |
| `Dialog` | `ReportDetailModal` hand-rolled focus trap | Escape, focus return, `aria-modal` |
| `Sheet` (drawer) | `ReceiptDrawer` | Right on desktop, bottom on mobile |
| `Tabs` | `Header` tab buttons | Roving tabindex |
| `Toast` (Sonner) | Hand-rolled toast (A7) | `aria-live="polite"`; bottom-centre on mobile |
| `Input`, `Select`, `Checkbox`, `Switch`, `RadioGroup` | Ad-hoc inputs | `border.input` token (fixes A4) |
| `Disclosure` / `Accordion` | — | "About this", "Checks we ran" |
| `Tooltip` / `Popover` | — | Never the only way to reach information |
| `Skeleton`, `Progress`, `Steps` | Spinner + timers | Real pipeline stages (Design 03 §5.3) |
| `DateField` (React Aria) | — | Consent expiry custom date; Indian locale |

### 5.2 Domain components (`components/domain/`)

| Component | Purpose | Key props / states | Source of spec |
|:---|:---|:---|:---|
| **`SealBadge` v2** | Trust ladder status (fixes A9) | `level: 4 \| 3 \| 2 \| 1 \| 0`; `issuer?`; compact/full | [AI Plan 05 §2](../ai-ml/05-Trust-Safety-and-Security-ML.md#2-trust-ladder-how-signals-combine-in-the-ui) |
| `VerificationSequence` | The focal "seal" moment | `phase: hashing \| reading_chain \| result`; `progress` (bytes) | Design 03 §4 |
| `ReceiptDrawer` v2 | Technical receipt + "Checks we ran" | signals list; explainer of what is/isn't proven | AI Plan 05 §3 |
| `TrajectoryChart` | Hero single-analyte line | points, lab markers, range band, method-change rules, `onSelect`, table toggle | AI Plan 02 §5 |
| `Sparkline` | Inline trend in tables | 6–12 points, no axes, end-point label | — |
| `RangeBar` | Value vs reference range | value, low, high, unit, `flag`, out-of-range text label | README §7.3 |
| `SignificanceLine` | RCV verdict sentence + "About this" | verdict enum | AI Plan 02 LB-1 |
| `SourceCropViewer` | Highlight source region in PDF | document, page, bbox; zoom; keyboard pan | README §7.3 |
| `CitationChip` | Link a sentence to its source | `observation_id \| (doc, page, bbox)`; opens SourceCropViewer | Design 04 §2 |
| `ReviewRow` / `ExtractionReviewTable` | Confirm extracted values | value, unit, `reviewReasons[]`, accept/correct | AI Plan 01 §3.1 |
| `ProvenanceLine` | "Written from 3 verified reports · Generated" | sources count, generated flag | Design 04 §1 |
| `UrgencyCard` | Red-flag escalation (NHS care-card style) | `level: emergency \| urgent \| routine` | Design 04 §8 |
| `ConsentPersonCard` | Who has access, expiry, last view, revoke | — | 04-Implementation-Plans 4.7 |
| `GrantDialog` + `ExpiryPicker` + `ScopeTree` | Grant consent (incl. NL draft prefill) | — | AI Plan 04 PA-7 |
| `ActivityTimeline` | Plain-language access log + anomaly alerts | — | AI Plan 05 TS-3 |
| `TranslationToggle` | "Translated — show original" | lang | AI Plan 04 PA-3 |
| `VoiceInputButton` | Push-to-talk with editable transcript | — | AI Plan 04 PA-4 |
| `BriefSection` | Clinician one-pager blocks | — | AI Plan 03 §2.4 |

### 5.3 SealBadge v2 visual spec

| Level | Icon | Label (en) | Text token | Fill | Border |
|:---:|:---|:---|:---|:---|:---|
| 4 | Shield-check | Verified from {issuer} | `status.trust.text-on-tint` | `status.trust.tint` | none |
| 3 | Check | Unchanged since you added it | `status.trust.text` | none | `border.hairline` |
| 2 | Alert-triangle | Unchanged since added · Edited before upload? | `status.caution.text` | none | `status.caution.text` @ 30% |
| 1 | Clock | Being sealed | `text.subtle` | none | dashed `border.hairline` |
| 0 | X-octagon | Doesn't match the sealed copy | `status.critical.text` | none | `status.critical.text` |

- **Never colour alone:** each level has a distinct icon *and* text.
- Compact variant (list rows) shows icon + short label; full label in `aria-label`.

---

## 6. Internationalisation

| Concern | Decision |
|:---|:---|
| Routing & messages | `next-intl` (or equivalent App Router i18n library) with ICU messages; locale segment `/[locale]/…` `[VERIFY library current for Next 16]` |
| Language attribute | `<html lang>` per locale; `lang` on any mixed-language block (translated summaries) for correct shaping and screen-reader voice |
| Numbers | `Intl.NumberFormat('en-IN')` (lakh/crore grouping for money); clinical values keep lab precision, never re-rounded |
| Dates | `Intl.DateTimeFormat('en-IN', { day: 'numeric', month: 'short', year: 'numeric' })` → "4 Sep 2026"; Hindi month names in `hi-IN` |
| Digits | Western Arabic digits default; Devanagari digits optional preference |
| Copy length | Layouts tested at +30% text length (Hindi strings typically longer) |
| Word budget | DESIGN.md's < 80 words per screen applies per locale |

---

## 7. Low-Bandwidth & Performance Budget

| Budget (dashboard route, mobile, 4G "slow") | Target |
|:---|:---|
| Initial JS (gz) | ≤ 130 KB |
| Motion JS (gz) | ≤ 15 KB (LazyMotion + NumberFlow) |
| Fonts | Inter Latin subset + Devanagari only when `hi` — ≤ 120 KB total |
| LCP | ≤ 2.5 s on mid-range Android (Moto G-class) |
| INP | ≤ 200 ms |
| CLS | ≤ 0.05 (fonts with `size-adjust` via `next/font`) |

---

## 8. Quality Gates & Testing

| Gate | Tooling | Fails when |
|:---|:---|:---|
| **Token contrast** | Script computing WCAG ratios for every `(text, background)` pair declared in `comp.tokens.json` usage manifest | Any text pair < 4.5:1 (or < 3:1 for large text/UI boundaries) |
| **Component a11y** | Storybook (or Ladle) + `@axe-core/playwright` per story | Any serious/critical violation |
| **Visual regression** | Playwright screenshots of stories and key pages (light, `hi` locale, reduced motion) | Pixel diff over threshold without approved baseline update |
| **Keyboard paths** | Playwright scripts: upload → review → confirm; grant → revoke; open receipt | Any step unreachable by keyboard |
| **Anti-slop lint** | Impeccable hook (`.codex/hooks.json`) + custom ESLint rules: no gradient text, no `font-mono` on non-code, no `uppercase tracking-*` eyebrows, ≤ 1 primary button per view | Violation |
| **Generated artefacts fresh** | `pnpm tokens:build && git diff --exit-code` | Drift |

Contrast script sketch (Python, mirrors the audit in Research §8):

```python
def rel_lum(hex_):
    r, g, b = (int(hex_[i:i+2], 16) / 255 for i in (1, 3, 5))
    f = lambda c: c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)

def ratio(a, b):
    hi, lo = sorted((rel_lum(a), rel_lum(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)
```

---

## 9. Work Breakdown

| # | Task | Est. | Depends | Fixes |
|:---|:---|:---:|:---|:---|
| 9.1 | Write DTCG token files (ref/sys/comp) with v2 values | 1 d | — | A1, A2, A3 |
| 9.2 | Style Dictionary v5 config + generated outputs + CI freshness check | 1 d | 9.1 | A1 |
| 9.3 | Contrast gate script + usage manifest | 0.5 d | 9.1 | A3, A4 |
| 9.4 | Tailwind v4 migration + visual regression baseline | 1.5 d | 9.2 | A6 |
| 9.5 | `next/font` Inter + Devanagari; `:lang(hi)` rules | 0.5 d | 9.4 | A5 |
| 9.6 | shadcn/ui init (confirm Base UI vs Radix default; ADR) + primitives themed | 2 d | 9.4 | A11 |
| 9.7 | Replace modal/drawer/toast/tabs with primitives | 1.5 d | 9.6 | A7, A11 |
| 9.8 | SealBadge v2 + trust ladder in list, detail, doctor views | 1 d | 9.6, AI Plan 05 | A9 |
| 9.9 | TrajectoryChart refactor (d3-scale, table toggle, lab markers) | 2 d | 9.4 | — |
| 9.10 | RangeBar, Sparkline, SourceCropViewer, CitationChip, ProvenanceLine | 3 d | 9.6 | — |
| 9.11 | ExtractionReviewTable + ReviewRow | 2 d | AI Plan 01 | — |
| 9.12 | UrgencyCard, TranslationToggle, VoiceInputButton, ActivityTimeline | 2 d | AI Plan 04/05 | — |
| 9.13 | Storybook/Ladle + axe + Playwright visual tests | 2 d | 9.6 | — |
| 9.14 | i18n scaffolding (`en`, `hi`) + formatting helpers | 1.5 d | 9.5 | — |
| 9.15 | Regenerate DESIGN.md front-matter from tokens; update README/Tech Spec token tables to link to DESIGN.md | 0.5 d | 9.2 | A1 |

**Total:** ≈ 22 days.

---

## 10. Definition of Done

- [ ] Single token source; DESIGN.md, CSS and Tailwind theme are generated and in sync (CI-enforced).
- [ ] All semantic text/background pairs ≥ 4.5:1; form-control boundaries ≥ 3:1.
- [ ] Inter (and Devanagari when `hi`) actually load via `next/font`; no CLS from fonts.
- [ ] Every dialog/drawer/toast uses an owned primitive with axe-clean stories.
- [ ] No report shows an origin claim it cannot prove (SealBadge v2 live).
- [ ] Hindi locale renders the dashboard without overflow at +30% copy length.
