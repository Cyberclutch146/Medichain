'use client';

import React, { useEffect, useRef, useState } from 'react';
import { AlertTriangle, CheckCircle2 } from 'lucide-react';
import { DoctorAccess } from '../types';
import type { ApiConsent, ApiDoctorProfile } from '../lib/api';
import { formatDay, shortName } from '../lib/consent';
import { Arrow } from './marketing/marks';

const GRANT_DAYS = 7;

/** "Dr. Arvind Rao, MD" → "AR"; "Dr. Meera Rao (demo)" → "MR". */
export function initials(name: string): string {
  const words = name.replace(/^Dr\.?\s+/, '').replace(/\(.*?\)|,.*$/g, '').trim().split(/\s+/);
  return ((words[0]?.[0] ?? '') + (words.length > 1 ? words[words.length - 1][0] : '')).toUpperCase();
}

function Avatar({ name, active, size = 'md' }: { name: string; active: boolean; size?: 'md' | 'lg' }) {
  return (
    <span
      aria-hidden="true"
      className={`mk-display grid flex-none place-items-center rounded-full bg-sage text-verdigris-deep transition-[filter,opacity] duration-deliberate ease-standard ${
        size === 'lg' ? 'h-16 w-16 text-[1.375rem]' : 'h-11 w-11 text-[1rem]'
      } ${active ? '' : 'opacity-60 grayscale'}`}
    >
      {initials(name)}
    </span>
  );
}

/** Days of access left, as a bar that drains on revoke and fills on grant (a real state change). */
function AccessBar({ access }: { access: DoctorAccess }) {
  const share = access.active ? Math.min(access.daysRemaining / GRANT_DAYS, 1) : 0;
  return (
    <div aria-hidden="true" className="h-[3px] w-full overflow-hidden rounded-full bg-rule-warm">
      <div className="h-full origin-left bg-verdigris transition-transform duration-deliberate ease-enter" style={{ transform: `scaleX(${share})` }} />
    </div>
  );
}

const accessLine = (access: DoctorAccess) =>
  access.active
    ? `${access.doctorName} can open your reports for ${access.daysRemaining} more days.`
    : `${access.doctorName} can’t open your reports.`;

/** Overview: who can see the record right now, and a way to change it. */
export function SharingStrip({ access, onManage }: { access: DoctorAccess; onManage: () => void }) {
  return (
    <section aria-labelledby="share-title" className="border-t border-ink pt-5">
      <h2 id="share-title" className="mk-display text-[1.625rem] font-[400] leading-tight tracking-[-0.015em]">
        Doctor access
      </h2>
      <div className="mt-5 flex items-start gap-3.5">
        <Avatar name={access.doctorName} active={access.active} />
        <p key={String(access.active)} className="mc-swap text-[0.9375rem] leading-relaxed text-ink-950/85">
          {accessLine(access)}
        </p>
      </div>
      <div className="mt-4">
        <AccessBar access={access} />
      </div>
      <button type="button" onClick={onManage} className="mk-link mt-4 min-h-[44px] text-[0.9375rem] text-ink">
        Manage access
        <Arrow size={16} />
      </button>
    </section>
  );
}

interface DoctorAccessCardProps {
  access: DoctorAccess;
  onRevokeAccess: () => void;
  onGrantAccess: () => void;
  onLookupDoctor?: (code: string) => Promise<ApiDoctorProfile>;
  onShareByCode?: (code: string) => Promise<void>;
  onInviteByPhone?: (phone: string) => Promise<void>;
  pendingInvites?: ApiConsent[];
}

export function DoctorAccessCard({
  access,
  onRevokeAccess,
  onGrantAccess,
  onLookupDoctor,
  onShareByCode,
  onInviteByPhone,
  pendingInvites = [],
}: DoctorAccessCardProps) {
  const [showConfirm, setShowConfirm] = useState(false);
  const [mode, setMode] = useState<'code' | 'phone'>('code');
  const [query, setQuery] = useState('');
  const [foundDoctor, setFoundDoctor] = useState<ApiDoctorProfile | null>(null);
  const [lookupError, setLookupError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const actionRef = useRef<HTMLButtonElement>(null);
  const prevActive = useRef(access.active);
  // Audit entries present at mount render statically; later ones expand in (Design Plan 06, M7).
  const seenIds = useRef(new Set(access.auditLog.map((e) => e.id)));

  const handleFindOrInvite = async (e: React.FormEvent) => {
    e.preventDefault();
    const val = query.trim();
    if (!val) {
      setLookupError(mode === 'code' ? 'Enter a doctor share code or registration number.' : 'Enter your doctor’s mobile number.');
      return;
    }
    setBusy(true);
    setLookupError(null);
    try {
      if (mode === 'code' && onLookupDoctor) {
        const doc = await onLookupDoctor(val);
        setFoundDoctor(doc);
      } else if (mode === 'phone' && onInviteByPhone) {
        await onInviteByPhone(val);
        setQuery('');
      }
    } catch (err) {
      setFoundDoctor(null);
      setLookupError(err instanceof Error ? err.message : 'Could not complete request.');
    } finally {
      setBusy(false);
    }
  };

  // After a grant or revoke the pressed button disappears; keep focus on the next action.
  useEffect(() => {
    if (prevActive.current !== access.active) actionRef.current?.focus();
    prevActive.current = access.active;
  }, [access.active]);

  useEffect(() => {
    access.auditLog.forEach((e) => seenIds.current.add(e.id));
  }, [access.auditLog]);

  return (
    <section
      aria-labelledby="doctor-title"
      className="rounded-[3px] border border-rule-warm bg-white p-6 shadow-[0_40px_80px_-50px_rgb(var(--color-ink-950-rgb)/0.45)] sm:p-10"
    >
      <div className="flex flex-wrap items-start justify-between gap-6">
        <div className="flex items-center gap-4">
          <Avatar name={access.doctorName} active={access.active} size="lg" />
          <div>
            <h2 id="doctor-title" className="mk-display text-[1.625rem] leading-tight tracking-[-0.015em]">
              {access.doctorName}
            </h2>
            <p className="mk-caption text-muted">{[access.title, access.institution].filter(Boolean).join(', ')}</p>
          </div>
        </div>
        <p key={String(access.active)} className="mc-swap text-right">
          {access.active ? (
            <>
              <span className="mk-display mk-num block text-[2.75rem] leading-none">{access.daysRemaining}</span>
              <span className="mk-caption text-muted">days left</span>
            </>
          ) : (
            <span className="mk-caption font-medium text-muted">Access stopped</span>
          )}
        </p>
      </div>

      <div className="mt-8">
        <AccessBar access={access} />
        <p key={`line-${access.active}`} className="mc-swap mk-caption mt-3 text-muted">
          {access.active
            ? access.expiresAt
              ? `Access ends on ${formatDay(access.expiresAt)}, on its own.`
              : 'Access ends on its own when the days run out.'
            : 'Your reports stay closed until you share again.'}
        </p>
      </div>

      <div className="mt-8 flex flex-wrap items-center gap-4">
        {!access.active ? (
          <button ref={actionRef} type="button" onClick={onGrantAccess} className="mc-swap mk-btn mk-btn--dark">
            Share for {GRANT_DAYS} days
            <Arrow size={16} />
          </button>
        ) : showConfirm ? (
          <div key="confirm" className="mc-swap flex flex-wrap items-center gap-x-4 gap-y-3">
            <span className="text-[0.9375rem] text-ink">Stop now? {shortName(access.doctorName)} loses access at once.</span>
            <button
              type="button"
              autoFocus
              onClick={() => {
                onRevokeAccess();
                setShowConfirm(false);
              }}
              className="mk-btn bg-vermilion text-paper [--btn-sweep:rgb(var(--color-ink-950-rgb)/0.25)]"
            >
              Stop sharing
            </button>
            <button type="button" onClick={() => setShowConfirm(false)} className="mk-link text-[0.9375rem] text-ink">
              Keep sharing
            </button>
          </div>
        ) : (
          <button
            ref={actionRef}
            key="revoke"
            type="button"
            onClick={() => setShowConfirm(true)}
            className="mc-swap mk-btn text-vermilion shadow-[inset_0_0_0_1px_rgb(var(--color-vermilion-rgb)/0.45)] [--btn-sweep:rgb(var(--color-vermilion-rgb)/0.08)]"
          >
            Stop sharing
          </button>
        )}
      </div>

      <div className="mt-12">
        {(onLookupDoctor || onInviteByPhone) && (
          <div className="mb-10 border-t border-rule-warm pt-8">
            <h3 className="mk-display text-[1.25rem] leading-tight text-ink">Find or invite a doctor</h3>
            <p className="mt-1.5 text-[0.9375rem] text-ink-950/75">
              {mode === 'code'
                ? 'Enter your doctor’s share code or medical registration number.'
                : 'Doctor not on MediChain yet? Invite them by mobile number — access stays pending until they verify.'}
            </p>
            <form onSubmit={handleFindOrInvite} className="mt-4 flex flex-wrap items-end gap-3" noValidate>
              <div className="min-w-[14rem] flex-1">
                <label htmlFor="doctor-find-input" className="mk-caption block font-medium text-muted">
                  {mode === 'code' ? 'Share code or registration number' : 'Doctor’s mobile number'}
                </label>
                <input
                  id="doctor-find-input"
                  type={mode === 'phone' ? 'tel' : 'text'}
                  value={query}
                  onChange={(e) => setQuery(e.target.value)}
                  placeholder={mode === 'code' ? 'DR-DEMO01' : '+91 98200 11223'}
                  className="mt-1.5 min-h-[48px] w-full rounded-[3px] border border-rule-strong/50 bg-surface px-4 text-[0.9375rem] text-ink focus:border-verdigris focus:outline-none focus:ring-1 focus:ring-verdigris"
                />
              </div>
              <button type="submit" disabled={busy} className="mk-btn mk-btn--dark min-h-[48px]">
                {busy ? 'Working…' : mode === 'code' ? 'Find doctor' : 'Send invite'}
                <Arrow size={16} />
              </button>
              <button
                type="button"
                onClick={() => {
                  setMode(mode === 'code' ? 'phone' : 'code');
                  setQuery('');
                  setFoundDoctor(null);
                  setLookupError(null);
                }}
                className="mk-link min-h-[44px] text-[0.9375rem] text-ink"
              >
                {mode === 'code' ? 'Invite by phone instead' : 'Use share code instead'}
              </button>
            </form>

            {lookupError && (
              <p role="alert" className="mt-3 text-[0.9375rem] text-vermilion">
                {lookupError}
              </p>
            )}

            {foundDoctor && onShareByCode && (
              <div className="mt-4 flex flex-wrap items-center justify-between gap-4 border-y border-rule-warm py-4">
                <div>
                  <p className="text-[0.9375rem] font-medium text-ink">{foundDoctor.full_name ?? 'Verified doctor'}</p>
                  <p className="mk-caption text-muted">
                    {[foundDoctor.specialty, foundDoctor.council, foundDoctor.registration_number].filter(Boolean).join(' · ')}
                  </p>
                </div>
                <button
                  type="button"
                  disabled={busy}
                  onClick={async () => {
                    setBusy(true);
                    try {
                      await onShareByCode(foundDoctor.share_code);
                      setFoundDoctor(null);
                      setQuery('');
                    } finally {
                      setBusy(false);
                    }
                  }}
                  className="mk-btn mk-btn--dark min-h-[44px]"
                >
                  Share for {GRANT_DAYS} days
                  <Arrow size={16} />
                </button>
              </div>
            )}

            {pendingInvites.length > 0 && (
              <ul className="mt-4 space-y-2">
                {pendingInvites.map((inv) => (
                  <li key={inv.id} className="mk-caption text-muted">
                    Pending verification: {inv.grantee_name ?? inv.grantee_phone} (expires {formatDay(inv.expires_at)})
                  </li>
                ))}
              </ul>
            )}
          </div>
        )}

        {access.anomalies && access.anomalies.length > 0 && (
          <div className="mb-8 border-t border-rule-warm pt-6">
            <h3 className="mk-caption flex items-center gap-1.5 font-medium text-vermilion">
              <AlertTriangle className="h-4 w-4" aria-hidden="true" />
              Unusual access patterns detected (indicators only)
            </h3>
            <ul className="mt-2 space-y-1.5 text-[0.9375rem] text-ink-950/85">
              {access.anomalies.map((a, idx) => (
                <li key={`${a.code}-${idx}`}>• {a.label}</li>
              ))}
            </ul>
          </div>
        )}

        {access.notifications && access.notifications.length > 0 && (
          <div className="mb-8 border-t border-rule-warm pt-6">
            <h3 className="mk-caption font-medium text-muted">Recent read receipts</h3>
            <ul className="mt-2 space-y-1.5 text-[0.9375rem] text-ink">
              {access.notifications.slice(0, 5).map((n) => (
                <li key={n.id} className="flex items-baseline justify-between gap-4">
                  <span>{n.message}</span>
                  <span className="mk-caption mk-num font-code text-muted">{n.sentAt}</span>
                </li>
              ))}
            </ul>
          </div>
        )}

        <div className="flex flex-wrap items-center justify-between gap-2">
          <h3 className="mk-caption font-medium text-muted">Access log</h3>
          {access.anchorIntact !== undefined && access.anchorIntact !== null && (
            <span className={`mk-caption flex items-center gap-1 font-medium ${access.anchorIntact ? 'text-verdigris-deep' : 'text-vermilion'}`}>
              {access.anchorIntact ? <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" /> : <AlertTriangle className="h-3.5 w-3.5" aria-hidden="true" />}
              {access.anchorIntact ? 'Merkle root verified on-chain' : 'Audit log mismatch against on-chain anchor'}
            </span>
          )}
        </div>
        <ol className="mt-3 border-t border-rule-warm">
          {access.auditLog.map((log) => {
            const fresh = !seenIds.current.has(log.id);
            return (
              <li key={log.id} className={fresh ? 'mc-insert' : undefined}>
                <div className={`flex items-baseline justify-between gap-4 border-b border-rule-warm py-3.5 ${fresh ? 'mc-insert-tint' : ''}`}>
                  <span>
                    <span className="block text-[0.9375rem] text-ink">{log.action}</span>
                    <span className="mk-caption text-muted">{log.actor}</span>
                  </span>
                  <span className="mk-caption mk-num whitespace-nowrap font-code text-muted">{log.timestamp}</span>
                </div>
              </li>
            );
          })}
        </ol>
      </div>
    </section>
  );
}
