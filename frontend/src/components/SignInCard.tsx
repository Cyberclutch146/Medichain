'use client';

import React, { useEffect, useState } from 'react';
import { Arrow } from './marketing/marks';
import {
  completeEmailLinkSignIn,
  DEV_LOGIN_ENABLED,
  isTwilioPhoneOtpEnabled,
  mountPhoneRecaptcha,
  resetPhoneRecaptcha,
  sendEmailOtp,
  sendPhoneOtp,
  signInWithEmailPassword,
  signInWithGoogle,
  verifyEmailOtp,
  verifyPhoneOtp,
  type AuthRole,
} from '../lib/auth';
import { isFirebaseConfigured } from '../lib/firebase';
import { devSignIn, errorMessage, exchangeSession } from '../lib/api';

interface SignInCardProps {
  role: AuthRole;
  onSignedIn: () => Promise<void> | void;
  demoEnabled?: boolean;
  firebaseEnabled?: boolean;
}

/**
 * Auth sign-in card (Firebase primary: Phone OTP, Email link/password, Google;
 * Supabase fallback when Firebase env is absent; Demo gated behind NEXT_PUBLIC_DEV_LOGIN=true).
 */
export function SignInCard({
  role,
  onSignedIn,
  demoEnabled = DEV_LOGIN_ENABLED,
  firebaseEnabled = isFirebaseConfigured(),
}: SignInCardProps) {
  const [channel, setChannel] = useState<'phone' | 'email'>('phone');
  const [emailMode, setEmailMode] = useState<'link' | 'password'>('link');
  const [createAccount, setCreateAccount] = useState(false);
  const [identifier, setIdentifier] = useState('');
  const [password, setPassword] = useState('');
  const [code, setCode] = useState('');
  const [step, setStep] = useState<'request' | 'verify'>('request');
  const [captchaVerified, setCaptchaVerified] = useState(false);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const useFirebasePhoneRecaptcha = firebaseEnabled && !isTwilioPhoneOtpEnabled();

  useEffect(() => {
    if (!useFirebasePhoneRecaptcha || channel !== 'phone' || step !== 'request') return;
    let active = true;
    setCaptchaVerified(false);
    mountPhoneRecaptcha('firebase-recaptcha-container', {
      onVerified: () => active && setCaptchaVerified(true),
      onExpired: () => active && setCaptchaVerified(false),
    }).catch((err) => {
      if (active) setError(errorMessage(err));
    });
    return () => {
      active = false;
      resetPhoneRecaptcha('firebase-recaptcha-container');
    };
  }, [channel, step, useFirebasePhoneRecaptcha]);

  useEffect(() => {
    if (!firebaseEnabled) return;
    completeEmailLinkSignIn(role)
      .then(async (tok) => {
        if (!tok) return;
        await exchangeSession(role);
        await onSignedIn();
      })
      .catch((err) => {
        setError(err instanceof Error ? err.message : 'Email sign-in link could not be verified.');
      });
  }, [firebaseEnabled, onSignedIn, role]);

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
        if (useFirebasePhoneRecaptcha && !captchaVerified) {
          setError('Complete the reCAPTCHA check above before requesting the SMS code.');
          return;
        }
        await sendPhoneOtp(target, 'firebase-recaptcha-container');
        setMessage(`We sent a 6-digit SMS verification code to ${target}.`);
        setStep('verify');
      } else if (emailMode === 'password') {
        if (password.length < 6) {
          setError('Enter a password of at least 6 characters.');
          return;
        }
        await signInWithEmailPassword(target, password, role, createAccount);
        await exchangeSession(role);
        await onSignedIn();
      } else {
        const redirectTo = typeof window !== 'undefined' ? window.location.href.split('#')[0] : undefined;
        await sendEmailOtp(target, redirectTo);
        setMessage(
          firebaseEnabled
            ? `Check ${target} and open the sign-in link to finish signing in.`
            : `Check ${target} for your sign-in link or 6-digit code.`
        );
        if (!firebaseEnabled) setStep('verify');
      }
    } catch (err) {
      setError(errorMessage(err));
      if (channel === 'phone' && useFirebasePhoneRecaptcha) {
        setCaptchaVerified(false);
        mountPhoneRecaptcha('firebase-recaptcha-container', {
          onVerified: () => setCaptchaVerified(true),
          onExpired: () => setCaptchaVerified(false),
        }).catch(() => {});
      }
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
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const handleGoogle = async () => {
    setBusy(true);
    setError(null);
    try {
      await signInWithGoogle(role);
      await exchangeSession(role);
      await onSignedIn();
    } catch (err) {
      setError(errorMessage(err));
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
          : emailMode === 'password'
            ? 'Sign in or create an account with your email and password.'
            : 'Enter your email address for a sign-in link.'}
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

          {channel === 'phone' && useFirebasePhoneRecaptcha && (
            <div className="space-y-1.5">
              <p className="mk-caption font-medium text-muted">
                {captchaVerified ? 'reCAPTCHA verified — ready to send SMS code.' : 'Verify you are human to receive SMS OTP'}
              </p>
              <div id="firebase-recaptcha-container" className="min-h-[78px]" />
            </div>
          )}

          {channel === 'email' && emailMode === 'password' && (
            <div className="space-y-3">
              <div>
                <label htmlFor="signin-password" className="mk-caption block font-medium text-muted">
                  Password
                </label>
                <input
                  id="signin-password"
                  type="password"
                  autoComplete={createAccount ? 'new-password' : 'current-password'}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="At least 6 characters"
                  className="mt-1.5 min-h-[48px] w-full rounded-[3px] border border-rule-strong/50 bg-surface px-4 text-[0.9375rem] text-ink focus:border-verdigris focus:outline-none focus:ring-1 focus:ring-verdigris"
                />
              </div>
              <label className="flex min-h-[36px] cursor-pointer items-center gap-2 text-[0.875rem] text-ink">
                <input
                  type="checkbox"
                  checked={createAccount}
                  onChange={(e) => setCreateAccount(e.target.checked)}
                  className="h-4 w-4 accent-verdigris"
                />
                Create a new account with this email
              </label>
            </div>
          )}

          {message && <p className="text-[0.9375rem] text-verdigris-deep">{message}</p>}

          {error && (
            <p role="alert" className="text-[0.9375rem] text-vermilion">
              {error}
            </p>
          )}

          <div className="flex flex-wrap items-center gap-4">
            <button type="submit" disabled={busy} className="mk-btn mk-btn--dark min-h-[48px]">
              {busy
                ? 'Working…'
                : channel === 'phone'
                  ? 'Send verification code'
                  : emailMode === 'password'
                    ? createAccount
                      ? 'Create account'
                      : 'Sign in with email'
                    : 'Send sign-in link'}
              <Arrow size={16} />
            </button>
            <button
              type="button"
              onClick={() => {
                setChannel(channel === 'phone' ? 'email' : 'phone');
                setIdentifier('');
                setPassword('');
                setMessage(null);
                setError(null);
              }}
              className="mk-link min-h-[44px] text-[0.9375rem] text-ink"
            >
              {channel === 'phone' ? 'Use email instead' : 'Use mobile number instead'}
            </button>
            {channel === 'email' && firebaseEnabled && (
              <button
                type="button"
                onClick={() => {
                  setEmailMode(emailMode === 'link' ? 'password' : 'link');
                  setError(null);
                  setMessage(null);
                }}
                className="mk-link min-h-[44px] text-[0.9375rem] text-verdigris-deep"
              >
                {emailMode === 'link' ? 'Use password instead' : 'Use magic link instead'}
              </button>
            )}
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

      {firebaseEnabled && step === 'request' && (
        <div className="mt-6 border-t border-rule-warm pt-5">
          <button
            type="button"
            disabled={busy}
            onClick={handleGoogle}
            className="mk-btn mk-btn--ghost-light min-h-[48px] w-full justify-center"
          >
            Continue with Google
          </button>
        </div>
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
