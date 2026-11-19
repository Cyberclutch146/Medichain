# Design Research — Modern UI Design Systems, Tokens & Animated Components

> **Version:** 1.0 · **Date:** 18 November 2026 · **Status:** Research report
> **Feeds:** [Design Plan 02 — Design System v2](./02-Design-System-v2-Implementation-Plan.md) · [Design Plan 03 — Motion](./03-Motion-and-Animated-Components-Plan.md) · [Design Plan 04 — AI Interaction Patterns](./04-AI-Interaction-Patterns.md)
> **Governing documents:** [DESIGN.md](../../DESIGN.md) (source of truth for tokens and gates) · [Design-context.md](../foundation/Design-context.md) · [PRODUCT.md](../../PRODUCT.md)
> **Tag convention:** `[FACT]` verified in §10 sources · `[VERIFY]` re-check before adoption · `[OPINION]` design judgement

---

## 1. Purpose & Method

MediChain's visual identity is deliberately *quiet*: warm paper, one verdigris accent under 5% of the viewport, no KPI confetti, no gradient text, no glass, one primary action per screen. The question for this research is not "what is trendy in 2026?" but:

> **Which ideas from today's best design systems and motion libraries make a calm clinical instrument *clearer, more accessible, and more trustworthy* — and which would quietly turn it into AI slop?**

**Method:** surveyed 10 design systems and ~15 component/motion libraries (web research, 18 Nov 2026), scored each against the criteria in §2, ran a **contrast audit of our own implemented tokens** (§8), and recorded explicit *Adopt / Adapt / Reject* decisions (§9).

---

## 2. Evaluation Criteria

| # | Criterion | Derived from |
|:---:|:---|:---|
| C1 | Supports calm, low-anxiety clinical tone (no spectacle) | DESIGN.md, Design-context §3 |
| C2 | WCAG 2.2 AA by default (contrast, focus, target size, reduced motion) | PRD NFR, PRODUCT.md |
| C3 | Works for Indic scripts, low literacy, low bandwidth, mid-range Android | PRD personas, India context |
| C4 | Compatible with Next.js App Router + React 19 + Tailwind | Current frontend |
| C5 | Small runtime cost (JS budget, no layout thrash) | Operate-mode performance |
| C6 | Passes the Hallmark/Impeccable anti-slop gates | Design-context §2 |
| C7 | Maintained, permissive licence, no lock-in | Solo-developer reality |

---

## 3. Design Systems Survey

| System | Owner | What it is best at | **Borrow** | **Reject** |
|:---|:---|:---|:---|:---|
| **NHS Design System** (v10) | NHS England | Health services for anxious, diverse users; content-first; components tested for keyboard a11y; updated for WCAG 2.2 `[FACT]` | **Care cards** (non-urgent / urgent / immediate) for red-flag escalation; "do and don't" lists; inset text & warning callouts; reading-age discipline; "test an existing component before inventing one" | Blue NHS brand palette and Frutiger; UK-specific service patterns |
| **GOV.UK Design System** | GDS | Transactional flows; evidence-based patterns | **"Check answers"** pattern for extraction confirmation; **error summary**; **summary list** for receipts; **notification banner** for "access revoked" confirmations | Its stark black/yellow focus style (we keep verdigris focus ring, adjusted for contrast) |
| **UX4G 3.0** (India) | MeitY / NeGD | Indian government services: WCAG 2.1 AA, RPwD Act 2016 alignment, 22 scheduled languages, low-literacy users, 2G networks, kiosks; React/Angular/Flutter/Web Components; 1K+ tokens `[FACT]` | **Indic typography and language-switch patterns**; low-bandwidth guidance; familiarity for Indian users who use government health apps (ABHA, Aarogya Setu); RPwD compliance framing | **Accessibility overlay widgets** — we build accessibility into components rather than bolting on a toolbar `[OPINION]`; government visual branding |
| **IBM Carbon** | IBM | Dense enterprise data; mature motion & data-viz guidance | **Productive vs. expressive motion** split (we use productive everywhere except one focal moment); data-viz guidance for small multiples and tables | IBM Plex as the primary face (now replaced by Inter in DESIGN.md); grid density for consumer screens |
| **GitHub Primer** | GitHub | Functional colour tokens with built-in contrast testing | **Functional (role-based) colour naming** and automated contrast checks in CI | Developer-centric density |
| **Atlassian Design System** | Atlassian | Semantic token taxonomy | Token naming grammar `color.text.subtle`, `color.border.input` | Product-specific component sprawl |
| **Material 3 Expressive** (2025) | Google | Spring-based motion schemes replacing duration curves; emotional emphasis `[FACT]` | **Critically damped springs** for drawer/sheet physics (no visible overshoot) | Shape morphing, bouncy overshoot, high-energy emphasis — wrong tone for health results |
| **Apple Liquid Glass** (2025) | Apple | Translucent, refractive layered UI | Nothing on surfaces; possibly the *principle* of content-first layering | **Translucency/blur** — legibility criticism `[FACT]`; DESIGN.md already bans frosted glass |
| **shadcn/ui** (+ Base UI / Radix) | Community / Vercel ecosystem | Copy-in, owned component source on accessible primitives; React 19 + Tailwind v4 | **Implementation substrate** — we own the code, theme via CSS variables | Default zinc/slate theme look; using it unthemed |
| **React Aria** | Adobe | Best-in-class accessible behaviour hooks, i18n dates/numbers (incl. non-Gregorian calendars) | Date/number fields and complex widgets where Base UI/Radix are thin | Full React Spectrum visual layer |

### 3.1 Key takeaways

1. **Health-specific systems converge on the same values we chose:** plain language, one task per screen, explicit urgency levels, conservative motion. NHS and GOV.UK give us *patterns*; we keep our own *material* (warm paper + verdigris).
2. **India-specific needs are under-served by global systems.** UX4G is the only surveyed system designed around 22 languages, low literacy and 2G. We borrow its Indic and low-bandwidth guidance, not its look.
3. **The 2025–26 "expressive" wave (Material 3 Expressive, Liquid Glass) is the wrong direction for clinical content.** We borrow only the *physics* (well-damped springs) and reject the *spectacle*.

---

## 4. Design Tokens — Standards & Tooling (2026)

| Topic | Finding | Decision |
|:---|:---|:---|
| **W3C DTCG format** | First stable spec **2025.10** published 28 Oct 2025 (Format + Resolver modules) `[FACT]` | Author tokens as DTCG JSON (`*.tokens.json`) |
| **Style Dictionary** | v5 builds on DTCG 2025.10 and exports CSS/SCSS/iOS/Android `[FACT: vendor docs]` | Use Style Dictionary v5 to generate CSS variables, Tailwind `@theme`, and a TS token module |
| **Other tools** | Tokens Studio, Terrazzo implement the stable spec `[FACT]` | Figma ↔ code sync via Tokens Studio if a designer joins |
| **Tailwind CSS v4** | CSS-first config via `@theme`; no `tailwind.config.js` by default; OKLCH default palette; `@import "tailwindcss"` `[FACT]` | Migrate from v3.4 (Design Plan 02 §4) |
| **OKLCH** | Perceptually uniform; broad browser support; Lightning CSS can emit fallbacks `[VERIFY support %]` | Store **hex as source** (contrast-audited), emit OKLCH for derived tints/hover states |

---

## 5. Component Substrate Options

| Option | Strengths | Weaknesses | Verdict |
|:---|:---|:---|:---|
| **shadcn/ui on Base UI** | Reported new default for shadcn projects since July 2026; Radix still supported; every component ships for both `[VERIFY — sources disagree on the CLI default]` | Some third-party add-ons assume Radix APIs | ✅ **Primary** (confirm default at `shadcn init`; record in ADR) |
| shadcn/ui on Radix | Most mature ecosystem | Radix maintenance pace has slowed historically `[OPINION]` | ✅ Acceptable alternative |
| React Aria Components | Strongest a11y + i18n | More verbose styling | ✅ For date/number inputs only |
| Full kits (MUI, Chakra, Mantine) | Fast start | Heavy, opinionated look, theme fights | ❌ |
| UX4G React (unofficial community port) | Indian familiarity | Unofficial, not maintained by NeGD `[FACT]` | ❌ (borrow guidance, not code) |

---

## 6. Motion & Animated Component Libraries

### 6.1 Motion engines

| Library / API | 2026 status | Cost | Fit for MediChain |
|:---|:---|:---|:---|
| **CSS transitions & keyframes** | Universal | 0 KB JS | ✅ Default for hover, focus, colour, simple enter/exit |
| **Motion for React** (formerly Framer Motion, v12) | Active; `layout`/`layoutId` FLIP, `AnimatePresence`; `LazyMotion` initial ≈ 4.6 KB, full ≈ 34 KB gz `[FACT: secondary]` | Small with `LazyMotion` + `m` | ✅ Presence (drawers, toasts), layout changes (lists, review table), springs |
| **React `<ViewTransition>`** | Stable in React 19.3 (Sept 2026) `[FACT: secondary]`; Next.js 16 integration still **experimental** behind `experimental.viewTransition` `[FACT]` | Native browser API | 🟡 Progressive enhancement for list → detail continuity, behind a flag |
| **CSS scroll-driven animations** | Baseline "newly available" — Firefox 159 enabled by default (Oct 2026); Chrome/Edge 115+, Safari 26 `[FACT]` | 0 KB JS | 🟡 Landing page only, with static fallback |
| **GSAP** | 100% free incl. former Club plugins since 30 Apr 2025; licence forbids use in competing visual animation builders `[FACT]` | ≈ 25 KB+ | ❌ App; 🟡 landing focal sequence only if CSS/Motion cannot express it |
| **Lottie / dotLottie** | Mature; good for linear illustrative loops | Player ≈ 50 KB+ | ❌ (no illustrative loops in our language) |
| **Rive** | Interactive state machines | Runtime WASM | 🟡 Revisit only if the Seal needs a designer-authored state machine |
| **AutoAnimate** | Zero-config list animation | ≈ 2 KB | 🟡 Alternative to Motion `layout` for simple lists |

### 6.2 Specialised components

| Component | Purpose | Verdict |
|:---|:---|:---|
| **NumberFlow** (`@number-flow/react`) | Accessible animated number transitions with tabular digits | ✅ Hero HbA1c value when switching points; significance Δ |
| **Sonner** | Accessible toast stack | ✅ Replace hand-rolled toast (currently uses undefined `animate-fade-in`) — `[VERIFY maintenance]` |
| **Vaul** | Mobile drawer with drag-to-dismiss | 🟡 Maintenance status unclear `[VERIFY]`; fallback = Base UI/Radix Dialog + Motion |
| **cmdk** | Command palette | ❌ Not needed for patients; 🟡 maybe for clinician patient search |

### 6.3 Animated component collections (Magic UI, Aceternity UI, motion-primitives, 21st.dev)

Magic UI advertises 150+ animated components; motion-primitives ~55, built on Tailwind v4 + Motion `[FACT]`. Most are designed for **marketing spectacle**. Audited against our gates:

| Pattern (as found in collections) | Gate violated | Verdict |
|:---|:---|:---|
| Shimmer / gradient text, aurora text | Gradient text ban | ❌ Reject |
| Border beams, shine borders, meteors, sparkles, particles | Decorative motion, AI-slop | ❌ Reject |
| Bento grids of animated feature tiles | KPI confetti / card-in-card | ❌ Reject |
| Marquee logo walls | Persuade-mode cliché; unverified social proof | ❌ Reject |
| Typewriter text for AI output | **Fake** streaming (dishonest latency) | ❌ Reject — stream real, verified sentences only |
| 3D tilt / cursor-follow cards, parallax | Motion without meaning; vestibular risk | ❌ Reject |
| Confetti on success | Trivialises health events | ❌ Reject |
| Animated number / counter | Explains value change | ✅ Adopt (NumberFlow) |
| Disclosure / accordion with height animation | Explains reveal | ✅ Adopt |
| Animated list (items enter in sequence) | Explains arrival of new items | 🟡 Adapt — activity timeline only, total stagger ≤ 150 ms |
| Text loop / rotating words | Distracts, harms comprehension | ❌ Reject |
| Morphing dialog / shared-element card → detail | Continuity | 🟡 Adapt via `layoutId`/ViewTransition, ≤ 300 ms |
| Skeleton shimmer | Functional loading cue | 🟡 Adapt — static skeleton + gentle opacity pulse; static under reduced motion |

> **Rule:** components may be *copied and rewritten* from collections; nothing is installed unaudited. Every animation must pass the "remove it — is meaning lost?" test from the Impeccable animate reference.

---

## 7. Charting & Data Visualisation

| Library | Notes | Verdict |
|:---|:---|:---|
| **Custom SVG + `d3-scale`/`d3-shape`** | Full control, tiny, matches the existing `HeroTrajectory`; we own accessibility | ✅ **Hero trajectory, sparklines, RangeBar** |
| **Recharts 3** | Most popular; SVG; no dedicated a11y layer `[FACT: secondary]` | 🟡 Clinician compare/multi-series views if custom becomes costly |
| **visx** | Low-level primitives; manual a11y `[FACT]` | 🟡 Alternative to custom SVG |
| **Tremor** | Dashboard layer on Recharts; KPI-card aesthetic | ❌ Encourages KPI confetti |

**Accessibility rule for every chart:** `role="img"` + concise `aria-label` summary, a keyboard-navigable point set, and a "Show as table" toggle with the same data — none of the surveyed libraries provide this out of the box.

---

## 8. Accessibility Audit of Current Tokens

Computed WCAG 2.x contrast ratios for tokens **as implemented** in `frontend/src/app/globals.css` (script in [Design Plan 02 §8](./02-Design-System-v2-Implementation-Plan.md#8-quality-gates--testing)):

| Foreground | on Surface `#FFFFFF` | on Paper `#F6F4EE` | on Sage `#DDE8E2` | Verdict |
|:---|:---:|:---:|:---:|:---|
| Ink `#111827` | 17.74 | 16.13 | 14.12 | ✅ |
| Muted `#6B7280` | 4.83 | **4.40** | **3.85** | ❌ fails AA for body text on paper and sage |
| Verdigris `#1F7A6D` | 5.17 | 4.70 | **4.11** | ⚠ fails AA as text on sage (verified pill) |
| Verdigris-hover `#186358` | 7.08 | 6.44 | 5.64 | ✅ |
| Amber `#B45309` (implemented) | 5.02 | 4.57 | 4.00 | ✅ on surface/paper; ⚠ on sage |
| Amber `#D97706` (DESIGN.md prose) | 3.19 | 2.90 | 2.54 | ❌ documentation drift — prose value never shipped |
| Vermilion `#DC2626` | 4.83 | **4.39** | 3.84 | ❌ fails AA on paper |
| White on Verdigris (primary button) | 5.17 | — | — | ✅ |
| Rule `#E5E7EB` (as input border) | 1.24 | 1.13 | — | ❌ fails WCAG 1.4.11 (3:1) when it is the only boundary of a form control |

**Proposed fixes (detailed in Design Plan 02 §3):**

| Token | Current | Proposed | New ratios (surface / paper / sage) |
|:---|:---|:---|:---|
| `muted` | `#6B7280` | **`#5F6673`** | 5.78 / 5.25 / 4.60 |
| `vermilion` | `#DC2626` | **`#B91C1C`** | 6.47 / 5.88 / — |
| `verdigris-deep` (text on sage) | — | **`#186358`** (reuse hover) | — / 6.44 / 5.64 |
| `rule-strong` (form-control borders) | — | **`#878E9B`** | 3.30 / 3.00 / — |
| `amber` (prose) | `#D97706` | **`#B45309`** (match code) | 5.02 / 4.57 / — |

The [critique snapshot](../../.impeccable/critique/2026-11-14T14-00-00Z__frontend-src-app-page-tsx.md) caught the amber issue; this audit shows muted and vermilion fail on the *paper* background, which the critique did not test.

---

## 9. Decisions (summary)

| # | Decision | Plan |
|:---:|:---|:---|
| D1 | Keep the Dose/Coral material, warm paper, single verdigris accent; fix contrast per §8 | 02 |
| D2 | Tokens authored in **DTCG 2025.10 JSON**, built with **Style Dictionary v5** to CSS vars + Tailwind v4 `@theme` + TS | 02 |
| D3 | Migrate **Tailwind 3.4 → 4**; load **Inter via `next/font`** (currently declared but never loaded) and **Noto Sans Devanagari** for Hindi | 02 |
| D4 | **shadcn/ui on Base UI** as owned primitives (Radix fallback); React Aria for date/number inputs | 02 |
| D5 | Borrow **NHS care cards** (urgency), **GOV.UK check-answers** (extraction confirm), **UX4G Indic/low-bandwidth guidance** | 02, 04 |
| D6 | Motion: **CSS first**, **Motion (LazyMotion)** for presence/layout, **NumberFlow** for values, **Sonner** for toasts, **ViewTransition** as flagged enhancement; no GSAP/Lottie in the app | 03 |
| D7 | One authored focal moment: **the Seal** (verification). Everything else is productive, ≤ 300 ms | 03 |
| D8 | Reject spectacle components from animated collections (§6.3) | 03 |
| D9 | Charts: **custom SVG + d3-scale**, mandatory table alternative | 02, 03 |
| D10 | AI surfaces follow provenance-first patterns; verbal (not %) confidence; no sparkle icons | 04 |

---

## 10. Sources

Research performed 18 November 2026. Several are secondary; items marked `[VERIFY]` above must be re-checked against primary docs at implementation time.

- NHS Design System & service manual: [service-manual.nhs.uk/design-system](https://service-manual.nhs.uk/design-system), [What's new](https://service-manual.nhs.uk/whats-new), [Accessibility — design](https://service-manual.nhs.uk/accessibility/design)
- UX4G (India): [ux4g.gov.in](https://ux4g.gov.in/), [Accessibility foundations](https://www.ux4g.gov.in/foundations/accessibility), [For developers](https://ux4g.gov.in/get-started/for-developers), [community React port (unofficial)](https://hopline-web.pages.dev/writing/ux4g-react/)
- Design Tokens Community Group stable spec 2025.10: [W3C announcement](https://w3.org/community/design-tokens/2025/10/28/design-tokens-specification-reaches-first-stable-version/), [designtokens.org TR 2025.10](https://www.designtokens.org/tr/2025.10/); Style Dictionary v5 note: [zeroheight help](https://help.zeroheight.com/hc/en-us/articles/48049028236187)
- Tailwind CSS v4 migration (secondary): [DEV Community guide](https://dev.to/akaranjkar08/tailwind-css-v4-everything-that-changed-and-how-to-migrate-2026-guide-3h49), [Digital Applied](https://www.digitalapplied.com/blog/tailwind-css-v4-2026-migration-best-practices)
- shadcn/ui primitives (secondary, conflicting on default): [21st.dev — Radix vs Base UI](https://21st.dev/blog/radix-base-ui-shadcn), [Aceternity — shadcn alternatives](https://ui.aceternity.com/blog/shadcn-ui-alternatives), [21st.dev — compatible libraries](https://21st.dev/blog/shadcn-compatible-component-libraries)
- Motion for React: [Reduce bundle size](https://motion.dev/docs/react-reduce-bundle-size), [Upgrade guide](https://motion.dev/docs/react-upgrade-guide)
- React/Next.js View Transitions: [React Labs post](https://react.dev/blog/2025/04/23/react-labs-view-transitions-activity-and-more), [Next.js view transitions guide](https://nextjs.org/docs/app/guides/view-transitions), [Next.js `viewTransition` config](https://nextjs.org/docs/app/api-reference/config/next-config-js/viewTransition)
- CSS scroll-driven animations Baseline: [web.dev — New to the web platform in October 2026](https://web.dev/blog/web-platform-10-2026)
- GSAP free licence: [Webflow announcement](https://webflow.com/blog/gsap-becomes-free), [GSAP standard licence](https://gsap.com/community/standard-license/)
- Lottie vs Rive: [pkgpulse comparison](https://www.pkgpulse.com/guides/lottie-vs-rive-vs-css-animations-web-animation-formats-2026), [LottieFiles](https://lottiefiles.com/blog/lottie-animations/lottiefiles-or-rive)
- NumberFlow: [GitHub barvian/number-flow](https://github.com/barvian/number-flow), [npm @number-flow/react](https://npmjs.com/package/@number-flow/react)
- Material 3 Expressive & Liquid Glass (secondary commentary): [9to5Google recap](https://9to5google.com/2025/12/27/recap-material-3-expressive/), [Orange Loops comparison](https://orangeloops.com/2025/12/liquid-glass-vs-material-3-expressive-next%e2%80%91gen-ui-design-compared/), [SQLI — accessibility of new mobile design systems](https://www.sqli.com/int-en/insights/accessibilite-numerique-mobile-nouveaux-design-systems-ios-android)
- Charting (secondary): [pkgpulse Recharts v3 vs Tremor vs Nivo](https://www.pkgpulse.com/guides/recharts-v3-vs-tremor-vs-nivo-react-charting-2026), [LogRocket top React chart libraries](https://blog.logrocket.com/top-5-react-chart-libraries/)
- AI UX patterns: [Google PAIR via Projects by IF](https://projectsbyif.com/work/google-ai-patterns), [AI UX Playground — trust patterns](https://www.aiuxplayground.com/patterns/trust), [Lazarev — AI UX patterns 2026](https://www.lazarev.agency/articles/ai-ux-patterns)
