/**
 * Deterministic arithmetic for biomarker trends (AI rule R1: numbers come from code).
 * No clinical judgement here: statuses stay as the issuing lab reported them.
 */

const round1 = (x: number) => Math.round(x * 10) / 10 || 0; // `|| 0` turns -0 into 0

export interface TrendSummary {
  first: number;
  last: number;
  /** Change in the biomarker's own unit (for HbA1c: percentage points), rounded to 0.1. */
  delta: number;
}

export function trendSummary(values: number[]): TrendSummary | null {
  if (values.length === 0) return null;
  const first = values[0];
  const last = values[values.length - 1];
  return { first, last, delta: round1(last - first) };
}

/** Y-axis range that always contains every value and the target, with breathing room. */
export function chartDomain(values: number[], target: number, pad = 0.3): [number, number] {
  const all = [...values, target];
  return [round1(Math.min(...all) - pad), round1(Math.max(...all) + pad)];
}
