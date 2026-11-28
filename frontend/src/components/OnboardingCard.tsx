'use client';

import React, { useState } from 'react';
import { Arrow } from './marketing/marks';

export interface OnboardingValues {
  full_name: string;
  date_of_birth: string;
  sex_at_birth: 'female' | 'male' | 'other' | 'prefer_not_to_say';
  preferred_language: 'en' | 'hi';
}

interface OnboardingCardProps {
  initialName?: string;
  initialLanguage?: 'en' | 'hi';
  onSubmit: (values: OnboardingValues) => Promise<void>;
}

/**
 * First-sign-in patient onboarding step (A1): collects name, DOB, sex at birth, and preferred
 * language for reference ranges, eGFR, and language-specific explanations.
 */
export function OnboardingCard({ initialName = '', initialLanguage = 'en', onSubmit }: OnboardingCardProps) {
  const [fullName, setFullName] = useState(initialName);
  const [dob, setDob] = useState('');
  const [sex, setSex] = useState<OnboardingValues['sex_at_birth']>('female');
  const [language, setLanguage] = useState<'en' | 'hi'>(initialLanguage);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const trimmed = fullName.trim();
    if (!trimmed) {
      setError('Enter your full name to continue.');
      return;
    }
    if (!dob) {
      setError('Enter your date of birth so lab ranges and kidney estimates fit you.');
      return;
    }
    setSaving(true);
    setError(null);
    try {
      await onSubmit({
        full_name: trimmed,
        date_of_birth: dob,
        sex_at_birth: sex,
        preferred_language: language,
      });
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not save your profile.');
    } finally {
      setSaving(false);
    }
  };

  return (
    <section
      aria-labelledby="onboarding-title"
      className="rounded-[3px] border border-rule-warm bg-paper p-6 shadow-[0_40px_80px_-50px_rgb(var(--color-ink-950-rgb)/0.45)] sm:p-10"
    >
      <h2 id="onboarding-title" className="mk-display text-[1.75rem] font-[400] leading-tight tracking-[-0.015em] text-ink">
        Complete your health profile
      </h2>
      <p className="mt-2 max-w-[38rem] text-[0.9375rem] leading-relaxed text-ink-950/80">
        Your age, sex at birth, and preferred language help us apply accurate reference ranges and explain your reports clearly.
      </p>

      <form onSubmit={handleSubmit} className="mt-6 grid max-w-[34rem] gap-5" noValidate>
        <div>
          <label htmlFor="onboard-name" className="mk-caption block font-medium text-muted">
            Full name
          </label>
          <input
            id="onboard-name"
            type="text"
            required
            value={fullName}
            onChange={(e) => setFullName(e.target.value)}
            placeholder="Asha Sharma"
            className="mt-1.5 min-h-[48px] w-full rounded-[3px] border border-rule-strong/50 bg-surface px-4 text-[0.9375rem] text-ink focus:border-verdigris focus:outline-none focus:ring-1 focus:ring-verdigris"
          />
        </div>

        <div className="grid grid-cols-1 gap-5 sm:grid-cols-2">
          <div>
            <label htmlFor="onboard-dob" className="mk-caption block font-medium text-muted">
              Date of birth
            </label>
            <input
              id="onboard-dob"
              type="date"
              required
              value={dob}
              onChange={(e) => setDob(e.target.value)}
              className="mk-num mt-1.5 min-h-[48px] w-full rounded-[3px] border border-rule-strong/50 bg-surface px-4 text-[0.9375rem] text-ink focus:border-verdigris focus:outline-none focus:ring-1 focus:ring-verdigris"
            />
          </div>

          <div>
            <label htmlFor="onboard-sex" className="mk-caption block font-medium text-muted">
              Sex at birth
            </label>
            <select
              id="onboard-sex"
              value={sex}
              onChange={(e) => setSex(e.target.value as OnboardingValues['sex_at_birth'])}
              className="mt-1.5 min-h-[48px] w-full rounded-[3px] border border-rule-strong/50 bg-surface px-4 text-[0.9375rem] text-ink focus:border-verdigris focus:outline-none focus:ring-1 focus:ring-verdigris"
            >
              <option value="female">Female</option>
              <option value="male">Male</option>
              <option value="other">Other</option>
              <option value="prefer_not_to_say">Prefer not to say</option>
            </select>
          </div>
        </div>

        <div>
          <label htmlFor="onboard-lang" className="mk-caption block font-medium text-muted">
            Preferred language
          </label>
          <select
            id="onboard-lang"
            value={language}
            onChange={(e) => setLanguage(e.target.value as 'en' | 'hi')}
            className="mt-1.5 min-h-[48px] w-full rounded-[3px] border border-rule-strong/50 bg-surface px-4 text-[0.9375rem] text-ink focus:border-verdigris focus:outline-none focus:ring-1 focus:ring-verdigris"
          >
            <option value="en">English</option>
            <option value="hi">हिन्दी (Hindi)</option>
          </select>
        </div>

        {error && (
          <p role="alert" className="text-[0.9375rem] text-vermilion">
            {error}
          </p>
        )}

        <div>
          <button type="submit" disabled={saving} className="mk-btn mk-btn--dark min-h-[48px]">
            {saving ? 'Saving…' : 'Save and continue'}
            <Arrow size={16} />
          </button>
        </div>
      </form>
    </section>
  );
}
