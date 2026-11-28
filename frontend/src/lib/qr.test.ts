import { describe, expect, it } from 'vitest';
import { encodeQrMatrix } from './qr';

describe('encodeQrMatrix', () => {
  it('encodes clinic desk share URLs with standard finder patterns deterministically', () => {
    const a = encodeQrMatrix('https://medichain.example/dashboard?share=DR-KULK99');
    const b = encodeQrMatrix('https://medichain.example/dashboard?share=DR-KULK99');
    expect(a).toEqual(b);
    expect(a.length).toBeGreaterThanOrEqual(25);
    // Top-left 7x7 finder outer ring
    for (let i = 0; i < 7; i++) {
      expect(a[0][i]).toBe(true);
      expect(a[6][i]).toBe(true);
      expect(a[i][0]).toBe(true);
      expect(a[i][6]).toBe(true);
    }
    // Center 3x3 finder core
    expect(a[3][3]).toBe(true);
  });
});
