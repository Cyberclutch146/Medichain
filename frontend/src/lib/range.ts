/** Reference-range text as printed by labs: "70 – 99", "< 7.0 for T2D", "> 60". */
export interface RefRange {
  low?: number;
  high?: number;
}

export function parseRange(text: string): RefRange | null {
  const nums = (text.match(/\d+(?:\.\d+)?/g) ?? []).map(Number);
  if (nums.length === 0) return null;
  if (/^\s*[<≤]/.test(text)) return { high: nums[0] }; // ignore later digits, e.g. the 2 in "T2D"
  if (/^\s*[>≥]/.test(text)) return { low: nums[0] };
  return nums.length >= 2 ? { low: nums[0], high: nums[1] } : null;
}

/** Positions (0–100 %) of the reference band and the value on a bar that always shows both. */
export function rangeBar(value: number, range: RefRange) {
  // A one-sided range ("< 7.0") still needs room on its open side, or the band reads as a sliver.
  const lo = Math.min(value, range.low ?? (range.high ?? value) * 0.6);
  const hi = Math.max(value, range.high ?? (range.low ?? value) * 1.4);
  const pad = (hi - lo || Math.abs(value) || 1) * 0.35;
  const min = lo - pad;
  const pct = (v: number) => ((v - min) / (hi + pad - min)) * 100;
  return {
    start: range.low === undefined ? 0 : pct(range.low),
    end: range.high === undefined ? 100 : pct(range.high),
    marker: pct(value),
  };
}
