import { createHash } from 'node:crypto';
import { describe, expect, it } from 'vitest';
import { ORIGINAL_VALUES, canonicalReport } from './specimen';
import { sha256Hex, sha256HexSync } from './sha256';

const nodeHash = (text: string) => createHash('sha256').update(text, 'utf8').digest('hex');

describe('tamper-demo hash contract', () => {
  it('browser hash of the sealed report equals the server (node:crypto) hash', async () => {
    const text = canonicalReport(ORIGINAL_VALUES);
    expect(await sha256Hex(text)).toBe(nodeHash(text));
  });

  it('surrounding whitespace in a value does not change the report', () => {
    expect(canonicalReport({ ...ORIGINAL_VALUES, hba1c: ' 7.4 ' })).toBe(canonicalReport(ORIGINAL_VALUES));
  });

  it('the plain-HTTP fallback matches node:crypto across SHA-256 padding edges', () => {
    for (const n of [0, 1, 55, 56, 63, 64, 65, 119, 200]) {
      const bytes = new Uint8Array(n).map((_, i) => (i * 31 + 7) & 0xff);
      expect(sha256HexSync(bytes), `length ${n}`).toBe(createHash('sha256').update(bytes).digest('hex'));
    }
  });

  it('changing any single value changes the fingerprint', async () => {
    const sealed = await sha256Hex(canonicalReport(ORIGINAL_VALUES));
    for (const key of Object.keys(ORIGINAL_VALUES) as (keyof typeof ORIGINAL_VALUES)[]) {
      const edited = await sha256Hex(canonicalReport({ ...ORIGINAL_VALUES, [key]: ORIGINAL_VALUES[key] + '1' }));
      expect(edited, key).not.toBe(sealed);
    }
  });
});
