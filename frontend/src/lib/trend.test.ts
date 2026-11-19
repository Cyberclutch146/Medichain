import { describe, expect, it } from 'vitest';
import { chartDomain, trendSummary } from './trend';

describe('trendSummary', () => {
  it('reports the change in points between first and last value', () => {
    expect(trendSummary([8.6, 8.0, 7.4])).toEqual({ first: 8.6, last: 7.4, delta: -1.2 });
  });

  it('handles one value and no values', () => {
    expect(trendSummary([7.1])).toEqual({ first: 7.1, last: 7.1, delta: 0 });
    expect(trendSummary([])).toBeNull();
  });
});

describe('chartDomain', () => {
  it('contains the target and every value', () => {
    const [min, max] = chartDomain([6.5, 9.4], 7.0);
    expect(min).toBeLessThan(6.5);
    expect(max).toBeGreaterThan(9.4);
  });

  it('includes the target even when every value is above it', () => {
    expect(chartDomain([8.6, 7.4], 7.0)[0]).toBeLessThan(7.0);
  });
});
