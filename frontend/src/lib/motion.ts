/**
 * Motion for React easing, mirroring the CSS tokens in globals.css (Design Plan 03 §3, Plan 06 §5).
 * One source instead of a copy per component.
 */
export const EASE = [0.16, 1, 0.3, 1] as const; // --motion-ease-enter: arrivals, and exits at a shorter duration
