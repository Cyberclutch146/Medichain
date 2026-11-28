'use client';

import React, { useState } from 'react';
import { Arrow } from './marketing/marks';
import type { ApiDoctorProfile } from '../lib/api';

interface DoctorApplicationCardProps {
  existing?: ApiDoctorProfile | null;
  onSubmit: (payload: { full_name: string; registration_number: string; council: string; specialty?: string }) => Promise<ApiDoctorProfile>;
}

/**
 * Clinician registration / verification application form (A3).
 * Everyone signs up as a patient first; doctors submit their registration number and council
 * for manual admin verification before receiving patient consents.
 */
export function DoctorApplicationCard({ existing = null, onSubmit }: DoctorApplicationCardProps) {
  const [profile, setProfile] = useState<ApiDoctorProfile | null>(existing);
  const [fullName, setFullName] = useState(existing?.full_name ?? '');
  const [regNo, setRegNo] = useState(existing?.registration_number ?? '');
  const [council, setCouncil] = useState(existing?.council ?? 'National Medical Commission');
  const [specialty, setSpecialty] = useState(existing?.specialty ?? '');
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!fullName.trim() || !regNo.trim() || !council.trim()) {
      setError('Enter your full name, medical registration number, and council.');
      return;
    }
    setSaving(true);
    setError(null);
    try {
      const saved = await onSubmit({
        full_name: fullName.trim(),
        registration_number: regNo.trim(),
        council: council.trim(),
        ...(specialty.trim() ? { specialty: specialty.trim() } : {}),
      });
      setProfile(saved);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not submit application.');
    } finally {
      setSaving(false);
    }
  };

  if (profile && profile.verification_status === 'pending') {
    return (
      <section
        aria-labelledby="doc-app-status"
        className="mx-auto max-w-[36rem] rounded-[3px] border border-rule-warm bg-paper p-6 shadow-[0_40px_80px_-50px_rgb(var(--color-ink-950-rgb)/0.45)] sm:p-10"
      >
        <h2 id="doc-app-status" className="mk-display text-[1.625rem] leading-tight tracking-[-0.015em] text-ink">
          Verification pending
        </h2>
        <p className="mt-3 text-[0.9375rem] leading-relaxed text-ink-950/80">
          Your registration <span className="mk-num font-code">{profile.registration_number}</span> ({profile.council}) is awaiting review. Once verified, patients can share records with your code <span className="mk-num font-code font-medium text-ink">{profile.share_code}</span>.
        </p>
      </section>
    );
  }

  return (
    <section
      aria-labelledby="doc-apply-title"
      className="mx-auto max-w-[36rem] rounded-[3px] border border-rule-warm bg-paper p-6 shadow-[0_40px_80px_-50px_rgb(var(--color-ink-950-rgb)/0.45)] sm:p-10"
    >
      <h2 id="doc-apply-title" className="mk-display text-[1.75rem] leading-tight tracking-[-0.015em] text-ink">
        Apply as a verified doctor
      </h2>
      <p className="mt-2 text-[0.9375rem] leading-relaxed text-ink-950/80">
        {profile?.verification_status === 'rejected'
          ? 'Your previous application was not approved. Update your registration details to reapply.'
          : 'Patients can only share reports with verified doctors. Submit your medical registration for review.'}
      </p>

      <form onSubmit={submit} className="mt-6 space-y-5" noValidate>
        <div>
          <label htmlFor="doc-name" className="mk-caption block font-medium text-muted">
            Full name
          </label>
          <input
            id="doc-name"
            type="text"
            value={fullName}
            onChange={(e) => setFullName(e.target.value)}
            placeholder="Dr. Meera Rao"
            className="mt-1.5 min-h-[48px] w-full rounded-[3px] border border-rule-strong/50 bg-surface px-4 text-[0.9375rem] text-ink focus:border-verdigris focus:outline-none focus:ring-1 focus:ring-verdigris"
          />
        </div>

        <div className="grid grid-cols-1 gap-5 sm:grid-cols-2">
          <div>
            <label htmlFor="doc-reg" className="mk-caption block font-medium text-muted">
              Registration number
            </label>
            <input
              id="doc-reg"
              type="text"
              value={regNo}
              onChange={(e) => setRegNo(e.target.value)}
              placeholder="NMC-123456"
              className="mt-1.5 min-h-[48px] w-full rounded-[3px] border border-rule-strong/50 bg-surface px-4 text-[0.9375rem] text-ink focus:border-verdigris focus:outline-none focus:ring-1 focus:ring-verdigris"
            />
          </div>

          <div>
            <label htmlFor="doc-council" className="mk-caption block font-medium text-muted">
              Medical council
            </label>
            <input
              id="doc-council"
              type="text"
              value={council}
              onChange={(e) => setCouncil(e.target.value)}
              className="mt-1.5 min-h-[48px] w-full rounded-[3px] border border-rule-strong/50 bg-surface px-4 text-[0.9375rem] text-ink focus:border-verdigris focus:outline-none focus:ring-1 focus:ring-verdigris"
            />
          </div>
        </div>

        <div>
          <label htmlFor="doc-specialty" className="mk-caption block font-medium text-muted">
            Specialty (optional)
          </label>
          <input
            id="doc-specialty"
            type="text"
            value={specialty}
            onChange={(e) => setSpecialty(e.target.value)}
            placeholder="Internal Medicine"
            className="mt-1.5 min-h-[48px] w-full rounded-[3px] border border-rule-strong/50 bg-surface px-4 text-[0.9375rem] text-ink focus:border-verdigris focus:outline-none focus:ring-1 focus:ring-verdigris"
          />
        </div>

        {error && (
          <p role="alert" className="text-[0.9375rem] text-vermilion">
            {error}
          </p>
        )}

        <button type="submit" disabled={saving} className="mk-btn mk-btn--dark min-h-[48px]">
          {saving ? 'Submitting…' : 'Submit for verification'}
          <Arrow size={16} />
        </button>
      </form>
    </section>
  );
}
