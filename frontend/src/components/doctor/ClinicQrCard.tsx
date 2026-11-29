'use client';

import React, { useMemo, useState } from 'react';
import { Check, Copy } from 'lucide-react';
import type { ApiDoctorProfile } from '../../lib/api';
import { encodeQrMatrix } from '../../lib/qr';

interface ClinicQrCardProps {
  profile: ApiDoctorProfile;
}

/**
 * Verified doctor's clinic-desk QR code card (B7).
 * Patients scan this QR at the desk (or enter the share code) to open a 2-tap consent grant.
 */
export function ClinicQrCard({ profile }: ClinicQrCardProps) {
  const [copied, setCopied] = useState(false);

  const shareUrl = useMemo(() => {
    const origin = typeof window !== 'undefined' && window.location.origin !== 'null' ? window.location.origin : '';
    return `${origin}/dashboard?share=${encodeURIComponent(profile.share_code)}`;
  }, [profile.share_code]);

  const matrix = useMemo(() => encodeQrMatrix(shareUrl), [shareUrl]);
  const modules = matrix.length;
  const pad = 2;
  const viewSize = modules + pad * 2;

  const copyLink = async () => {
    try {
      await navigator.clipboard?.writeText(shareUrl);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      setCopied(false);
    }
  };

  return (
    <aside aria-labelledby="clinic-qr-title" className="print:hidden">
      <h2 id="clinic-qr-title" className="mk-caption font-medium text-muted">
        Clinic desk QR
      </h2>
      <p className="mt-2 border-t border-rule-warm pt-3 text-[0.875rem] leading-relaxed text-ink-950/80">
        Patients scan this, or enter <span className="font-code font-medium text-ink">{profile.share_code}</span>, to share their reports with you.
      </p>

      <div className="mt-3 flex justify-start">
        <svg
          role="img"
          aria-label={`Clinic desk QR code for ${profile.share_code}`}
          viewBox={`0 0 ${viewSize} ${viewSize}`}
          className="h-36 w-36 text-ink"
          shapeRendering="crispEdges"
        >
          <rect width={viewSize} height={viewSize} fill="rgb(var(--color-paper-rgb))" />
          {matrix.map((row, r) =>
            row.map((dark, c) =>
              dark ? (
                <rect key={`${r}-${c}`} x={c + pad} y={r + pad} width={1} height={1} fill="currentColor" />
              ) : null
            )
          )}
        </svg>
      </div>

      <div className="mt-3 flex items-center justify-between gap-2">
        <span className="font-code text-[0.8125rem] font-semibold tracking-wide text-ink">{profile.share_code}</span>
        <button
          type="button"
          onClick={copyLink}
          className="mk-link min-h-[44px] text-[0.8125rem] text-verdigris-deep"
        >
          {copied ? <Check className="h-3.5 w-3.5" aria-hidden="true" /> : <Copy className="h-3.5 w-3.5" aria-hidden="true" />}
          {copied ? 'Link copied' : 'Copy share link'}
        </button>
      </div>
    </aside>
  );
}
