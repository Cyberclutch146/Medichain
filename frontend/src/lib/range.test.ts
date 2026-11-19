import { describe, expect, it } from 'vitest';
import { parseRange, rangeBar } from './range';

describe('parseRange', () => {
  it('reads the formats the mock labs print', () => {
    expect(parseRange('70 – 99')).toEqual({ low: 70, high: 99 });
    expect(parseRange('0.6 – 1.1')).toEqual({ low: 0.6, high: 1.1 });
    expect(parseRange('< 7.0 for T2D')).toEqual({ high: 7 });
    expect(parseRange('> 60')).toEqual({ low: 60 });
    expect(parseRange('see report')).toBeNull();
  });
});

describe('rangeBar', () => {
  it('puts an in-range value inside the band', () => {
    const b = rangeBar(85, { low: 70, high: 99 });
    expect(b.marker).toBeGreaterThan(b.start);
    expect(b.marker).toBeLessThan(b.end);
  });

  it('puts an out-of-range value outside the band, still on the bar', () => {
    const b = rangeBar(7.4, { high: 7 });
    expect(b.marker).toBeGreaterThan(b.end);
    expect(b.marker).toBeLessThanOrEqual(100);
    expect(b.start).toBe(0);
    expect(b.end).toBeGreaterThan(50); // the "below 7.0" zone is most of the bar, not a sliver
  });
});
