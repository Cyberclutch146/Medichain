'use client';

import React, { useEffect, useRef, useState } from 'react';
import { DoctorAccess } from '../types';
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
}

export function DoctorAccessCard({ access, onRevokeAccess, onGrantAccess }: DoctorAccessCardProps) {
  const [showConfirm, setShowConfirm] = useState(false);
  const actionRef = useRef<HTMLButtonElement>(null);
  const prevActive = useRef(access.active);
  // Audit entries present at mount render statically; later ones expand in (Design Plan 06, M7).
  const seenIds = useRef(new Set(access.auditLog.map((e) => e.id)));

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
        <h3 className="mk-caption font-medium text-muted">Access log</h3>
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
