'use client';

import React from 'react';
import { AlertTriangle, ShieldCheck } from 'lucide-react';
import type { TrustState } from '../types';
import { SealMark } from './marketing/marks';

function PendingMark() {
  return (
    <svg aria-hidden="true" width="22" height="22" viewBox="0 0 40 40" fill="none">
      <circle cx="20" cy="20" r="17" stroke="currentColor" strokeWidth="1.75" strokeDasharray="5 4" />
    </svg>
  );
}

/**
 * Three-state trust ladder on the main canvas (B3):
 * 1. Issued by lab (signature verified)
 * 2. Unchanged since you added it
 * 3. Signs of editing found (TS-1 structural forensics indicator)
 * Never colour alone: every state renders an icon and plain-language label.
 */
export function TrustBadge({
  trustState,
  verifiedAuthentic,
  compact = false,
}: {
  trustState?: TrustState;
  verifiedAuthentic: boolean;
  compact?: boolean;
}) {
  if (!trustState) {
    return (
      <span className={`flex items-center gap-1.5 text-[0.8125rem] font-medium ${verifiedAuthentic ? 'text-verdigris-deep' : 'text-muted'}`}>
        {verifiedAuthentic ? <SealMark size={22} animate={false} /> : <PendingMark />}
        <span className={compact ? 'hidden row-wide:inline' : ''}>{verifiedAuthentic ? 'Sealed' : 'Not yet verified'}</span>
      </span>
    );
  }

  if (trustState === 'lab_signed') {
    return (
      <span className="flex items-center gap-1.5 text-[0.8125rem] font-medium text-verdigris-deep">
        <ShieldCheck className="h-[18px] w-[18px] flex-shrink-0" aria-hidden="true" />
        <span className={compact ? 'hidden row-wide:inline' : ''}>Issued by lab (signature verified)</span>
      </span>
    );
  }

  if (trustState === 'unchanged_since_upload') {
    return (
      <span className="flex items-center gap-1.5 text-[0.8125rem] font-medium text-verdigris-deep">
        <SealMark size={22} animate={false} />
        <span className={compact ? 'hidden row-wide:inline' : ''}>Unchanged since you added it</span>
      </span>
    );
  }

  if (trustState === 'signs_of_editing') {
    return (
      <span className="flex items-center gap-1.5 text-[0.8125rem] font-medium text-vermilion">
        <AlertTriangle className="h-[18px] w-[18px] flex-shrink-0" aria-hidden="true" />
        <span className={compact ? 'hidden row-wide:inline' : ''}>Signs of editing found</span>
      </span>
    );
  }

  return (
    <span className="flex items-center gap-1.5 text-[0.8125rem] font-medium text-muted">
      <PendingMark />
      <span className={compact ? 'hidden row-wide:inline' : ''}>Not yet verified</span>
    </span>
  );
}
