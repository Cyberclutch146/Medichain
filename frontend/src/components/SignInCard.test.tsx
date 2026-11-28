import React from 'react';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { SignInCard } from './SignInCard';
import { axeViolations } from '../test/axe';
import * as authLib from '../lib/auth';
import * as apiLib from '../lib/api';

describe('SignInCard', () => {
  afterEach(() => {
    vi.unstubAllEnvs();
    vi.restoreAllMocks();
  });

  it('supports phone OTP primary sign-in and email fallback without demo mode by default', async () => {
    const user = userEvent.setup();
    const onSignedIn = vi.fn().mockResolvedValue(undefined);
    vi.spyOn(authLib, 'sendPhoneOtp').mockResolvedValue(undefined);
    vi.spyOn(authLib, 'verifyPhoneOtp').mockResolvedValue('tok-123');
    vi.spyOn(apiLib, 'exchangeSession').mockResolvedValue({ id: 'u1', role: 'patient', email: null, full_name: null, phone: '+919876543210' });

    const { container } = render(<SignInCard role="patient" onSignedIn={onSignedIn} demoEnabled={false} />);
    expect(await axeViolations(container)).toEqual([]);
    expect(screen.queryByText(/continue as demo/i)).toBeNull();

    // Switch to email fallback and back to phone.
    await user.click(screen.getByRole('button', { name: /use email instead/i }));
    expect(screen.getByLabelText(/email address/i)).toBeTruthy();
    await user.click(screen.getByRole('button', { name: /use mobile number instead/i }));

    await user.type(screen.getByLabelText(/mobile number/i), '+919876543210');
    await user.click(screen.getByRole('button', { name: /send verification code/i }));

    await waitFor(() => expect(screen.getByLabelText(/6-digit verification code/i)).toBeTruthy());
    await user.type(screen.getByLabelText(/6-digit verification code/i), '654321');
    await user.click(screen.getByRole('button', { name: /verify and sign in/i }));

    await waitFor(() => {
      expect(authLib.verifyPhoneOtp).toHaveBeenCalledWith('+919876543210', '654321', 'patient');
      expect(apiLib.exchangeSession).toHaveBeenCalledWith('patient');
      expect(onSignedIn).toHaveBeenCalled();
    });
  });

  it('shows demo sign-in only when demoEnabled is true', async () => {
    const user = userEvent.setup();
    const onSignedIn = vi.fn().mockResolvedValue(undefined);
    vi.spyOn(apiLib, 'devSignIn').mockResolvedValue('demo-tok');
    vi.spyOn(apiLib, 'exchangeSession').mockResolvedValue({ id: 'u1', role: 'doctor', email: null, full_name: null, phone: null });

    render(<SignInCard role="doctor" onSignedIn={onSignedIn} demoEnabled={true} />);
    await user.click(screen.getByRole('button', { name: /continue as demo doctor/i }));

    await waitFor(() => {
      expect(apiLib.devSignIn).toHaveBeenCalledWith('doctor');
      expect(onSignedIn).toHaveBeenCalled();
    });
  });

  it('supports Firebase Google and email/password flows when firebaseEnabled is true', async () => {
    const user = userEvent.setup();
    const onSignedIn = vi.fn().mockResolvedValue(undefined);
    vi.spyOn(authLib, 'completeEmailLinkSignIn').mockResolvedValue(null);
    vi.spyOn(authLib, 'signInWithGoogle').mockResolvedValue('fb-google-tok');
    vi.spyOn(authLib, 'signInWithEmailPassword').mockResolvedValue('fb-email-tok');
    vi.spyOn(apiLib, 'exchangeSession').mockResolvedValue({ id: 'u-fb', role: 'patient', email: 'asha@example.com', full_name: 'Asha', phone: null });

    const { container } = render(<SignInCard role="patient" onSignedIn={onSignedIn} demoEnabled={false} firebaseEnabled={true} />);
    expect(await axeViolations(container)).toEqual([]);

    await user.click(screen.getByRole('button', { name: /continue with google/i }));
    await waitFor(() => {
      expect(authLib.signInWithGoogle).toHaveBeenCalledWith('patient');
      expect(apiLib.exchangeSession).toHaveBeenCalledWith('patient');
    });

    await user.click(screen.getByRole('button', { name: /use email instead/i }));
    await user.click(screen.getByRole('button', { name: /use password instead/i }));
    await user.type(screen.getByLabelText(/email address/i), 'asha@example.com');
    await user.type(screen.getByLabelText(/password/i), 'secret123');
    await user.click(screen.getByRole('button', { name: /sign in with email/i }));
    await waitFor(() => {
      expect(authLib.signInWithEmailPassword).toHaveBeenCalledWith('asha@example.com', 'secret123', 'patient', false);
    });
  });

  it('mounts reCAPTCHA widget cleanly for Firebase phone OTP and completes SMS login', async () => {
    vi.stubEnv('NEXT_PUBLIC_PHONE_OTP_PROVIDER', 'firebase');
    const user = userEvent.setup();
    const onSignedIn = vi.fn().mockResolvedValue(undefined);
    vi.spyOn(authLib, 'completeEmailLinkSignIn').mockResolvedValue(null);
    const mountSpy = vi.spyOn(authLib, 'mountPhoneRecaptcha').mockImplementation(async (_id, cbs) => {
      cbs?.onVerified?.();
    });
    vi.spyOn(authLib, 'resetPhoneRecaptcha').mockImplementation(() => {});
    vi.spyOn(authLib, 'sendPhoneOtp').mockResolvedValue(undefined);
    vi.spyOn(authLib, 'verifyPhoneOtp').mockResolvedValue('fb-sms-tok');
    vi.spyOn(apiLib, 'exchangeSession').mockResolvedValue({
      id: 'u-sms',
      role: 'patient',
      email: null,
      full_name: null,
      phone: '+917439033504',
    });

    render(<SignInCard role="patient" onSignedIn={onSignedIn} demoEnabled={false} firebaseEnabled={true} />);
    await waitFor(() => expect(mountSpy).toHaveBeenCalled());
    await waitFor(() => expect(screen.getByText(/reCAPTCHA verified/i)).toBeTruthy());

    await user.type(screen.getByLabelText(/mobile number/i), '+917439033504');
    await user.click(screen.getByRole('button', { name: /send verification code/i }));

    await waitFor(() => expect(authLib.sendPhoneOtp).toHaveBeenCalledWith('+917439033504', 'firebase-recaptcha-container'));
    await waitFor(() => expect(screen.getByLabelText(/6-digit verification code/i)).toBeTruthy());
    await user.type(screen.getByLabelText(/6-digit verification code/i), '123456');
    await user.click(screen.getByRole('button', { name: /verify and sign in/i }));

    await waitFor(() => {
      expect(authLib.verifyPhoneOtp).toHaveBeenCalledWith('+917439033504', '123456', 'patient');
      expect(onSignedIn).toHaveBeenCalled();
    });
  });

  it('uses Twilio Phone OTP without Firebase reCAPTCHA while keeping Firebase Google/email enabled', async () => {
    vi.stubEnv('NEXT_PUBLIC_PHONE_OTP_PROVIDER', 'twilio');
    const user = userEvent.setup();
    const onSignedIn = vi.fn().mockResolvedValue(undefined);
    const mountSpy = vi.spyOn(authLib, 'mountPhoneRecaptcha');
    vi.spyOn(authLib, 'completeEmailLinkSignIn').mockResolvedValue(null);
    vi.spyOn(authLib, 'sendPhoneOtp').mockResolvedValue(undefined);
    vi.spyOn(authLib, 'verifyPhoneOtp').mockResolvedValue('twilio-jwt');
    vi.spyOn(apiLib, 'exchangeSession').mockResolvedValue({
      id: 'u-tw',
      role: 'patient',
      email: null,
      full_name: null,
      phone: '+919876543210',
    });

    render(<SignInCard role="patient" onSignedIn={onSignedIn} demoEnabled={false} firebaseEnabled={true} />);
    expect(mountSpy).not.toHaveBeenCalled();
    expect(screen.getByRole('button', { name: /continue with google/i })).toBeTruthy();

    await user.type(screen.getByLabelText(/mobile number/i), '+919876543210');
    await user.click(screen.getByRole('button', { name: /send verification code/i }));
    await waitFor(() => expect(authLib.sendPhoneOtp).toHaveBeenCalledWith('+919876543210', 'firebase-recaptcha-container'));
  });
});
