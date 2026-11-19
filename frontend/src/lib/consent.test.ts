import { describe, expect, it } from 'vitest';
import { formatDay, grantAccess, revokeAccess, shareReport } from './consent';
import { INITIAL_DOCTOR_ACCESS } from '../data/mockData';

const NOW = new Date('2026-11-19T06:30:00Z'); // 12:00 IST

describe('consent transitions', () => {
  it('grant sets an expiry 7 days from now and logs it', () => {
    const next = grantAccess({ ...INITIAL_DOCTOR_ACCESS, active: false }, NOW);
    expect(next.active).toBe(true);
    expect(next.daysRemaining).toBe(7);
    expect(formatDay(next.expiresAt!)).toBe('26 Nov 2026');
    expect(next.auditLog[0].action).toBe('Granted 7-day consultation access');
    expect(next.auditLog).toHaveLength(INITIAL_DOCTOR_ACCESS.auditLog.length + 1);
  });

  it('revoke stops access and logs it', () => {
    const next = revokeAccess(INITIAL_DOCTOR_ACCESS, NOW);
    expect(next.active).toBe(false);
    expect(next.auditLog[0].action).toMatch(/^Stopped access for Dr\. Arvind Rao/);
  });

  it('share is refused while access is paused', () => {
    const paused = revokeAccess(INITIAL_DOCTOR_ACCESS, NOW);
    expect(shareReport(paused, 'Lipid panel', NOW)).toEqual({ ok: false, reason: 'access-paused' });
  });

  it('share while active is logged', () => {
    const result = shareReport(INITIAL_DOCTOR_ACCESS, 'Lipid panel', NOW);
    expect(result.ok).toBe(true);
    if (result.ok) expect(result.access.auditLog[0].action).toBe('Shared “Lipid panel”');
  });

  it('log entries get unique ids', () => {
    const twice = revokeAccess(grantAccess(INITIAL_DOCTOR_ACCESS, NOW), NOW);
    const ids = twice.auditLog.map((e) => e.id);
    expect(new Set(ids).size).toBe(ids.length);
  });
});
