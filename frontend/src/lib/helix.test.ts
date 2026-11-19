import { describe, expect, it } from 'vitest';
import { HELIX_SPACING, helixRungs } from './helix';

describe('helixRungs', () => {
  const W = 200;
  const H = 400;

  it('lays one rung per spacing step down the band, all inside it', () => {
    const rungs = helixRungs(W, H, 0, 0);
    expect(rungs.length).toBeGreaterThanOrEqual(Math.floor(H / HELIX_SPACING) - 1);
    expect(rungs.length).toBeLessThanOrEqual(Math.ceil(H / HELIX_SPACING) + 1);
    for (const r of rungs) {
      expect(r.y).toBeGreaterThan(0);
      expect(r.y).toBeLessThan(H);
    }
  });

  it('fades the strand out at the top and bottom, full strength in the middle', () => {
    const rungs = helixRungs(W, H, 0, 0);
    expect(rungs[0].alpha).toBeLessThan(1);
    expect(rungs[rungs.length - 1].alpha).toBeLessThan(1);
    expect(Math.max(...rungs.map((r) => r.alpha))).toBe(1);
    expect(rungs.every((r) => r.alpha > 0 && r.alpha <= 1)).toBe(true);
  });

  it('keeps the two strands opposite: mirrored about the axis, one in front, one behind', () => {
    for (const r of helixRungs(W, H, 0.7, 13)) {
      expect((r.x1 + r.x2) / 2).toBeCloseTo(W / 2);
      expect(r.z1).toBeCloseTo(-r.z2);
      expect(Math.abs(r.z1)).toBeLessThanOrEqual(1);
    }
  });

  it('bends the axis by the given offset at each rung', () => {
    for (const r of helixRungs(W, H, 0, 0, () => 12)) expect((r.x1 + r.x2) / 2).toBeCloseTo(W / 2 + 12);
  });

  it('flows downward as flow grows', () => {
    const offset = (flow: number) => helixRungs(W, H, 0, flow).map((r) => r.y % HELIX_SPACING);
    expect(offset(0).every((o) => o === 0)).toBe(true);
    expect(offset(10).every((o) => Math.abs(o - 10) < 1e-9)).toBe(true);
  });

  it('fits a narrow column: the radius never exceeds a third of the width', () => {
    for (const r of helixRungs(90, H, 0, 0)) expect(Math.abs(r.x1 - r.x2) / 2).toBeLessThanOrEqual(90 * 0.32 + 1e-9);
  });
});
