'use client';

import React, { useState } from 'react';
import { Arrow } from './marketing/marks';
import { DEV_LOGIN_ENABLED, sendEmailOtp, sendPhoneOtp, verifyEmailOtp, verifyPhoneOtp, type AuthRole } from '../lib/auth';
import { devSignIn, exchangeSession } from '../lib/api';

interface SignInCardProps {
  role: AuthRole;
  onSignedIn: () => Promise<void> | void;
  demoEnabled?: boolean;
}

/**
 * Supabase Auth sign-in card (A2): Phone OTP primary, email magic link / OTP fallback.
 * Demo sign-in is shown strictly when NEXT_PUBLIC_DEV_LOGIN=true.
 */
export function SignInCard({ role, onSignedIn, demoEnabled = DEV_LOGIN_ENABLED }: SignInCardProps) {
  const [channel, setChannel] = useState<'phone' | 'email'>('phone');
  const [identifier, setIdentifier] = useState('');
  const [code, setCode] = useState('');
  const [step, setStep] = useState<'request' | 'verify'>('request');
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const requestCode = async (e: React.FormEvent) => {
    e.preventDefault();
    const target = identifier.trim();
    if (!target) {
      setError(channel === 'phone' ? 'Enter your mobile number with country code (e.g. +919876543210).' : 'Enter your email address.');
      return;
    }
    setBusy(true);
    setError(null);
    setMessage(null);
    try {
      if (channel === 'phone') {
        await sendPhoneOtp(target);
        setMessage(`We sent a 6-digit verification code to ${target}.`);
      } else {
        const redirectTo = typeof window !== 'undefined' ? window.location.href.split('#')[0] : undefined;
        await sendEmailOtp(target, redirectTo);
        setMessage(`Check ${target} for your sign-in link or 6-digit code.`);
      }
      setStep('verify');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not send sign-in code.');
    } finally {
      setBusy(false);
    }
  };

  const verifyCode = async (e: React.FormEvent) => {
    e.preventDefault();
    const target = identifier.trim();
    const otp = code.trim();
    if (!otp) {
      setError('Enter the verification code.');
      return;
    }
    setBusy(true);
    setError(null);
    try {
      if (channel === 'phone') {
        await verifyPhoneOtp(target, otp, role);
      } else {
        await verifyEmailOtp(target, otp, role);
      }
      await exchangeSession(role);
      await onSignedIn();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Verification failed.');
    } finally {
      setBusy(false);
    }
  };

  const handleDemo = async () => {
    setBusy(true);
    setError(null);
    try {
      await devSignIn(role);
      await exchangeSession(role);
      await onSignedIn();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Demo sign-in failed.');
    } finally {
      setBusy(false);
    }
  };

  return (
    <section
      aria-labelledby="signin-title"
      className="mx-auto max-w-[34rem] rounded-[3px] border border-rule-warm bg-paper p-6 shadow-[0_40px_80px_-50px_rgb(var(--color-ink-950-rgb)/0.45)] sm:p-10"
    >
      <h2 id="signin-title" className="mk-display text-[1.75rem] font-[400] leading-tight tracking-[-0.015em] text-ink">
        {role === 'doctor' ? 'Doctor sign-in' : 'Sign in to your record'}
      </h2>
      <p className="mt-2 text-[0.9375rem] leading-relaxed text-ink-950/80">
        {channel === 'phone'
          ? 'Use your mobile number to receive a one-time verification code.'
          : 'Enter your email address for a magic sign-in link or one-time code.'}
      </p>

      {step === 'request' ? (
        <form onSubmit={requestCode} className="mt-6 space-y-5" noValidate>
          <div>
            <label htmlFor="signin-identifier" className="mk-caption block font-medium text-muted">
              {channel === 'phone' ? 'Mobile number' : 'Email address'}
            </label>
            <input
              id="signin-identifier"
              type={channel === 'phone' ? 'tel' : 'email'}
              autoComplete={channel === 'phone' ? 'tel' : 'email'}
              value={identifier}
              onChange={(e) => setIdentifier(e.target.value)}
              placeholder={channel === 'phone' ? '+91 98765 43210' : 'asha@example.com'}
              className="mt-1.5 min-h-[48px] w-full rounded-[3px] border border-rule-strong/50 bg-surface px-4 text-[0.9375rem] text-ink focus:border-verdigris focus:outline-none focus:ring-1 focus:ring-verdigris"
            />
          </div>

          {error && (
            <p role="alert" className="text-[0.9375rem] text-vermilion">
              {error}
            </p>
          )}

          <div className="flex flex-wrap items-center gap-4">
            <button type="submit" disabled={busy} className="mk-btn mk-btn--dark min-h-[48px]">
              {busy ? 'Sending…' : channel === 'phone' ? 'Send verification code' : 'Send sign-in link'}
              <Arrow size={16} />
            </button>
            <button
              type="button"
              onClick={() => {
                setChannel(channel === 'phone' ? 'email' : 'phone');
                setIdentifier('');
                setError(null);
              }}
              className="mk-link min-h-[44px] text-[0.9375rem] text-ink"
            >
              {channel === 'phone' ? 'Use email instead' : 'Use mobile number instead'}
            </button>
          </div>
        </form>
      ) : (
        <form onSubmit={verifyCode} className="mt-6 space-y-5" noValidate>
          {message && <p className="text-[0.9375rem] text-verdigris-deep">{message}</p>}
          <div>
            <label htmlFor="signin-otp" className="mk-caption block font-medium text-muted">
              6-digit verification code
            </label>
            <input
              id="signin-otp"
              type="text"
              inputMode="numeric"
              autoComplete="one-time-code"
              value={code}
              onChange={(e) => setCode(e.target.value)}
              placeholder="123456"
              className="mk-num mt-1.5 min-h-[48px] w-full rounded-[3px] border border-rule-strong/50 bg-surface px-4 font-code text-[0.9375rem] text-ink focus:border-verdigris focus:outline-none focus:ring-1 focus:ring-verdigris"
            />
          </div>

          {error && (
            <p role="alert" className="text-[0.9375rem] text-vermilion">
              {error}
            </p>
          )}

          <div className="flex flex-wrap items-center gap-4">
            <button type="submit" disabled={busy} className="mk-btn mk-btn--dark min-h-[48px]">
              {busy ? 'Verifying…' : 'Verify and sign in'}
              <Arrow size={16} />
            </button>
            <button
              type="button"
              onClick={() => {
                setStep('request');
                setCode('');
                setError(null);
              }}
              className="mk-link min-h-[44px] text-[0.9375rem] text-ink"
            >
              Change {channel === 'phone' ? 'number' : 'email'}
            </button>
          </div>
        </form>
      )}

      {demoEnabled && (
        <div className="mt-8 border-t border-rule-warm pt-6">
          <p className="mk-caption text-muted">Local demo environment</p>
          <button
            type="button"
            disabled={busy}
            onClick={handleDemo}
            className="mk-link mt-2 min-h-[44px] text-[0.9375rem] text-ink"
          >
            {role === 'doctor' ? 'Continue as demo doctor (Dr. Meera Rao)' : 'Continue as demo patient (Asha Sharma)'}
            <Arrow size={16} />
          </button>
        </div>
      )}
    </section>
  );
}
