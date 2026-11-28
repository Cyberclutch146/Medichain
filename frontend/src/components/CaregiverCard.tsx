'use client';

import React, { useState } from 'react';
import { Arrow } from './marketing/marks';
import type { ApiCareSummary } from '../lib/api';

interface CaregiverCardProps {
  summary: ApiCareSummary;
  activePatientId: string | null;
  onSelectPatient: (patientId: string | null) => void;
  onInviteCaregiver: (phone: string, scope: 'view' | 'manage') => Promise<void>;
  onAcceptInvite: (relationshipId: string) => Promise<void>;
  onRevokeRelationship: (relationshipId: string) => Promise<void>;
  onCreateDependant: (payload: {
    full_name: string;
    date_of_birth?: string;
    sex_at_birth?: 'female' | 'male' | 'other' | 'prefer_not_to_say';
  }) => Promise<void>;
}

/**
 * Family caregivers and guardian-managed dependants (A5).
 * Allows switching between own record and a parent/minor's record, inviting family caregivers,
 * accepting incoming invites, and creating dependant profiles.
 */
export function CaregiverCard({
  summary,
  activePatientId,
  onSelectPatient,
  onInviteCaregiver,
  onAcceptInvite,
  onRevokeRelationship,
  onCreateDependant,
}: CaregiverCardProps) {
  const [phone, setPhone] = useState('');
  const [scope, setScope] = useState<'view' | 'manage'>('manage');
  const [depName, setDepName] = useState('');
  const [depDob, setDepDob] = useState('');
  const [depSex, setDepSex] = useState<'female' | 'male' | 'other' | 'prefer_not_to_say'>('female');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const submitInvite = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!phone.trim()) {
      setError('Enter your family member’s mobile number.');
      return;
    }
    setBusy(true);
    setError(null);
    try {
      await onInviteCaregiver(phone.trim(), scope);
      setPhone('');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not send care invite.');
    } finally {
      setBusy(false);
    }
  };

  const submitDependant = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!depName.trim()) {
      setError('Enter the dependant’s full name.');
      return;
    }
    setBusy(true);
    setError(null);
    try {
      await onCreateDependant({
        full_name: depName.trim(),
        ...(depDob ? { date_of_birth: depDob } : {}),
        sex_at_birth: depSex,
      });
      setDepName('');
      setDepDob('');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not add dependant profile.');
    } finally {
      setBusy(false);
    }
  };

  return (
    <section
      aria-labelledby="family-title"
      className="space-y-10 rounded-[3px] border border-rule-warm bg-white p-6 shadow-[0_40px_80px_-50px_rgb(var(--color-ink-950-rgb)/0.45)] sm:p-10"
    >
      <div>
        <h2 id="family-title" className="mk-display text-[1.625rem] leading-tight tracking-[-0.015em] text-ink">
          Family &amp; dependants
        </h2>
        <p className="mt-2 text-[0.9375rem] text-ink-950/80">
          Switch to a parent or minor’s record you manage, or invite a trusted family member to help review your reports.
        </p>

        <div className="mt-5 flex flex-wrap gap-3">
          <button
            type="button"
            onClick={() => onSelectPatient(null)}
            aria-pressed={activePatientId === null}
            className={`min-h-[44px] rounded-[3px] border px-4 text-[0.9375rem] transition-colors ${
              activePatientId === null ? 'border-ink bg-ink text-paper' : 'border-rule-warm bg-paper text-ink hover:border-ink'
            }`}
          >
            My own record
          </button>
          {summary.as_caregiver.map((rel) => (
            <button
              key={rel.id}
              type="button"
              onClick={() => onSelectPatient(rel.patient_id)}
              aria-pressed={activePatientId === rel.patient_id}
              className={`min-h-[44px] rounded-[3px] border px-4 text-[0.9375rem] transition-colors ${
                activePatientId === rel.patient_id ? 'border-ink bg-ink text-paper' : 'border-rule-warm bg-paper text-ink hover:border-ink'
              }`}
            >
              {rel.patient_name ?? 'Family member'} ({rel.scope})
            </button>
          ))}
        </div>
      </div>

      {summary.incoming_invites.length > 0 && (
        <div className="border-t border-rule-warm pt-6">
          <h3 className="mk-caption font-medium text-muted">Pending family invites for you</h3>
          <ul className="mt-3 space-y-3">
            {summary.incoming_invites.map((inv) => (
              <li key={inv.id} className="flex flex-wrap items-center justify-between gap-4 border-b border-rule-warm pb-3">
                <span className="text-[0.9375rem] text-ink">
                  {inv.patient_name ?? 'A family member'} invited you ({inv.scope} access)
                </span>
                <button type="button" disabled={busy} onClick={() => onAcceptInvite(inv.id)} className="mk-btn mk-btn--dark min-h-[44px]">
                  Accept
                  <Arrow size={16} />
                </button>
              </li>
            ))}
          </ul>
        </div>
      )}

      <div className="border-t border-rule-warm pt-6">
        <h3 className="mk-display text-[1.25rem] text-ink">Invite a family caregiver</h3>
        <form onSubmit={submitInvite} className="mt-4 flex flex-wrap items-end gap-3" noValidate>
          <div className="min-w-[14rem] flex-1">
            <label htmlFor="cg-phone" className="mk-caption block font-medium text-muted">
              Caregiver’s mobile number
            </label>
            <input
              id="cg-phone"
              type="tel"
              value={phone}
              onChange={(e) => setPhone(e.target.value)}
              placeholder="+91 98000 00002"
              className="mt-1.5 min-h-[48px] w-full rounded-[3px] border border-rule-strong/50 bg-surface px-4 text-[0.9375rem] text-ink focus:border-verdigris focus:outline-none focus:ring-1 focus:ring-verdigris"
            />
          </div>
          <div>
            <label htmlFor="cg-scope" className="mk-caption block font-medium text-muted">
              Permission
            </label>
            <select
              id="cg-scope"
              value={scope}
              onChange={(e) => setScope(e.target.value as 'view' | 'manage')}
              className="mt-1.5 min-h-[48px] rounded-[3px] border border-rule-strong/50 bg-surface px-4 text-[0.9375rem] text-ink focus:border-verdigris focus:outline-none focus:ring-1 focus:ring-verdigris"
            >
              <option value="manage">View &amp; manage</option>
              <option value="view">View only</option>
            </select>
          </div>
          <button type="submit" disabled={busy} className="mk-btn mk-btn--dark min-h-[48px]">
            Send invite
            <Arrow size={16} />
          </button>
        </form>

        {summary.as_patient.length > 0 && (
          <ul className="mt-4 border-t border-rule-warm">
            {summary.as_patient.map((rel) => (
              <li key={rel.id} className="flex flex-wrap items-center justify-between gap-4 border-b border-rule-warm py-3">
                <span className="text-[0.9375rem] text-ink">
                  {rel.caregiver_name ?? rel.caregiver_phone} · <span className="mk-caption text-muted">{rel.scope} ({rel.status})</span>
                </span>
                <button
                  type="button"
                  onClick={() => onRevokeRelationship(rel.id)}
                  className="mk-caption min-h-[44px] px-2 text-vermilion underline underline-offset-4"
                >
                  Remove
                </button>
              </li>
            ))}
          </ul>
        )}
      </div>

      <div className="border-t border-rule-warm pt-6">
        <h3 className="mk-display text-[1.25rem] text-ink">Add a dependant profile (parent or minor)</h3>
        <form onSubmit={submitDependant} className="mt-4 grid gap-4 sm:grid-cols-3" noValidate>
          <div>
            <label htmlFor="dep-name" className="mk-caption block font-medium text-muted">
              Full name
            </label>
            <input
              id="dep-name"
              type="text"
              value={depName}
              onChange={(e) => setDepName(e.target.value)}
              placeholder="Sita Sharma"
              className="mt-1.5 min-h-[48px] w-full rounded-[3px] border border-rule-strong/50 bg-surface px-4 text-[0.9375rem] text-ink focus:border-verdigris focus:outline-none focus:ring-1 focus:ring-verdigris"
            />
          </div>
          <div>
            <label htmlFor="dep-dob" className="mk-caption block font-medium text-muted">
              Date of birth
            </label>
            <input
              id="dep-dob"
              type="date"
              value={depDob}
              onChange={(e) => setDepDob(e.target.value)}
              className="mk-num mt-1.5 min-h-[48px] w-full rounded-[3px] border border-rule-strong/50 bg-surface px-4 text-[0.9375rem] text-ink focus:border-verdigris focus:outline-none focus:ring-1 focus:ring-verdigris"
            />
          </div>
          <div>
            <label htmlFor="dep-sex" className="mk-caption block font-medium text-muted">
              Sex at birth
            </label>
            <select
              id="dep-sex"
              value={depSex}
              onChange={(e) => setDepSex(e.target.value as 'female' | 'male' | 'other' | 'prefer_not_to_say')}
              className="mt-1.5 min-h-[48px] w-full rounded-[3px] border border-rule-strong/50 bg-surface px-4 text-[0.9375rem] text-ink focus:border-verdigris focus:outline-none focus:ring-1 focus:ring-verdigris"
            >
              <option value="female">Female</option>
              <option value="male">Male</option>
              <option value="other">Other</option>
              <option value="prefer_not_to_say">Prefer not to say</option>
            </select>
          </div>
          <div className="sm:col-span-3">
            <button type="submit" disabled={busy} className="mk-btn mk-btn--dark min-h-[48px]">
              Add dependant
              <Arrow size={16} />
            </button>
          </div>
        </form>
      </div>

      {error && (
        <p role="alert" className="text-[0.9375rem] text-vermilion">
          {error}
        </p>
      )}
    </section>
  );
}
