# Context prompt: DNA helix section divider

Paste this into Claude Code from the root of the existing landing-page project. Put `dna-helix.js` (included in this handoff) somewhere Claude Code can read it, e.g. `design-handoff/dna-helix.js`.

---

I have a design prototype for an animated DNA divider and I need it to fit properly into this codebase. Read the prototype source and the relevant parts of our project, then review it. **Don't change any files yet.** Give me a written review first.

## What the design is

- **Purpose:** a section divider band on the landing page of a medical biotech startup. It sits between two content sections (for example "01 — Discovery" and "02 — Platform").
- **Visual:** a vertical DNA double helix that flows from the top of the band to the bottom.
  - Each strand is a chain of shaded 3D spheres. Base-pair rungs run between the strands, with small nucleotide spheres on each rung.
  - Depth is shown by size and blur: front spheres are larger and sharp, back spheres are smaller and blurred.
  - The strand fades out over the top and bottom 90px of the band.
- **Interactions:**
  - **Mouse:** the helix bends toward the cursor's height and twists with the cursor's horizontal position, with smoothing.
  - **Scroll / wheel:** the animation speeds up, then slows back to the base speed.
  - **Hover:** the nearest base pair highlights and grows. A canvas-drawn label appears with a hairline leader line, showing the pair (`G — C`), its index (`BP 0142`) and the base names.
- **Three style variants were prototyped:**
  1. `theme="light"`: gold and ink on the paper ground.
  2. `theme="dark"`: gold glow on a warm near-black band (#1f1d1c) with gold hairline borders.
  3. `variant="ghost"`: larger backbone spheres, thin rungs only, stronger depth blur, framed by thin vertical rules and a rotated italic caption.
- **Design language (Classical design system):**
  - Ground #f3f2f2, ink #201f1d, a single gold accent #b68235 with a 100–900 ramp (#e1ad66, #7d5411, #5a3b0a, and so on).
  - Headings in Cormorant Garamond, body text in Lora.
  - Thin hairline rules (16% ink), no solid accent fills, very light shadows only.

## The implementation as built

- `dna-helix.js` is a dependency-free custom element, `<dna-helix>`, that draws on a 2D `<canvas>`.
- **Attributes:**
  - `theme` (`light` | `dark`)
  - `variant` (`ghost`)
  - `speed` (default 1)
  - `depth-blur` (0–1)
  - `scroll-boost` (`true` / `false`)
  - `mouse` (`true` / `false`)
- **How it works:**
  - It fills its parent; the parent sets the height (620px in the prototype).
  - A ResizeObserver handles sizing, with DPR capped at 2.
  - It runs a single `requestAnimationFrame` loop.
  - Sphere sprites are pre-rendered per color and blur level (7 levels) and cached.
  - Draw items are depth-sorted every frame.
  - It adds `scroll` and `wheel` listeners on `window` and removes them on disconnect.
- **Colors** are hard-coded hex values inside a `THEMES` object. They are not read from CSS variables.

## What I want from you

1. **Fit with the stack.** Look at our framework, component conventions, styling approach and build tooling. Recommend how this should live here: a wrapped custom element, a native component with a ref and an effect, or something else. Show the file location and API you would use.
2. **Design tokens.** Map every hard-coded color and font to our existing tokens or CSS variables. Suggest reading them at runtime (for example `getComputedStyle`) so theme changes carry through. List anything with no match.
3. **Performance.** Check:
   - the per-frame closure allocation and sort
   - sprite cache growth
   - the cost of `ctx.filter` blur, and Safari, which doesn't support canvas filters
   - pausing when the band is off-screen (IntersectionObserver)
   - pausing when the tab is hidden
   - DPR and mobile cost

   Propose concrete fixes.
4. **Accessibility.**
   - Honor `prefers-reduced-motion`: show a static frame, or slow it right down with no scroll boost.
   - Add an `aria-hidden` or `role="img"` label.
   - Hover-only information needs a keyboard or touch equivalent, or should be marked decorative.
   - Check the contrast of the hover label on both themes.
5. **Interaction on touch.** Decide what replaces mouse bend and hover on mobile.
6. **Robustness.**
   - SSR / hydration safety (`customElements` and `window` access)
   - double registration under HMR
   - behaviour when several instances run at once
   - cleanup on unmount
7. **Responsive behaviour.** Check band height across breakpoints, helix radius versus narrow widths, and hover-label placement and clipping near the edges.
8. **Variant choice.** Say which of the three variants fits our existing landing page best given its current sections and palette, and why.

Format: a prioritized list (must-fix / should-fix / nice-to-have), each item with the file and line, the problem, and the proposed change. Then give a short integration plan. Wait for my go-ahead before editing.
