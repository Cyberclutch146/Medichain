import type { DoctorAccess } from '../types';

/**
 * Consent state transitions for the prototype. Pure functions: callers pass `now`, so the
 * dates are real at runtime and fixed in tests. Every transition writes an audit entry.
 */

const DAY_MS = 86_400_000;
const PATIENT = 'Asha Sharma';
const TZ = 'Asia/Kolkata';

// "4 Sep 2026", as the lab reports print it. en-IN and current en-GB data abbreviate to "Sept",
// so take en-US month names and set the order ourselves.
const DAY_PARTS = new Intl.DateTimeFormat('en-US', { day: 'numeric', month: 'short', year: 'numeric', timeZone: TZ });
export const formatDay = (iso: string) => {
  const p = Object.fromEntries(DAY_PARTS.formatToParts(new Date(iso)).map((x) => [x.type, x.value]));
  return `${p.day} ${p.month} ${p.year}`;
};

/** "Dr. Arvind Rao, MD" or "Dr. Meera Rao (demo)" → "Dr. Arvind Rao" / "Dr. Meera Rao", for buttons and prompts. */
export const shortName = (name: string) => name.replace(/\s*\(.*?\)|,.*$/g, '').trim();

export const formatStamp = (now: Date) =>
  now.toLocaleString('en-IN', { day: 'numeric', month: 'short', hour: 'numeric', minute: '2-digit', timeZone: TZ });

function withLog(access: DoctorAccess, action: string, now: Date): DoctorAccess {
  const entry = { id: `log-${now.getTime()}-${access.auditLog.length}`, timestamp: formatStamp(now), action, actor: PATIENT };
  return { ...access, auditLog: [entry, ...access.auditLog] };
}

export function grantAccess(access: DoctorAccess, now: Date, days = 7): DoctorAccess {
  const expiresAt = new Date(now.getTime() + days * DAY_MS).toISOString();
  return withLog({ ...access, active: true, daysRemaining: days, expiresAt }, `Granted ${days}-day consultation access`, now);
}

export function revokeAccess(access: DoctorAccess, now: Date): DoctorAccess {
  return withLog({ ...access, active: false }, `Stopped access for ${access.doctorName}`, now);
}

export type ShareResult = { ok: true; access: DoctorAccess } | { ok: false; reason: 'access-paused' };

/** Sharing is refused while consent is paused; a successful share is logged. */
export function shareReport(access: DoctorAccess, reportTitle: string, now: Date): ShareResult {
  if (!access.active) return { ok: false, reason: 'access-paused' };
  return { ok: true, access: withLog(access, `Shared “${reportTitle}”`, now) };
}
