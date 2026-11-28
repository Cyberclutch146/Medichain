import {
  createUserWithEmailAndPassword,
  GoogleAuthProvider,
  isSignInWithEmailLink,
  RecaptchaVerifier,
  sendSignInLinkToEmail,
  signInWithEmailAndPassword,
  signInWithEmailLink,
  signInWithPhoneNumber,
  signInWithPopup,
  signOut,
  type ConfirmationResult,
} from 'firebase/auth';
import { getFirebaseAuth, initFirebaseAnalytics, isFirebaseConfigured } from './firebase';

export type AuthRole = 'patient' | 'doctor';

export const SUPABASE_URL = (process.env.NEXT_PUBLIC_SUPABASE_URL ?? '').replace(/\/$/, '');
export const SUPABASE_ANON_KEY = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY ?? '';
export const DEV_LOGIN_ENABLED = process.env.NEXT_PUBLIC_DEV_LOGIN === 'true';
const PHONE_API_URL = (process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1').replace(/\/$/, '');

export function isTwilioPhoneOtpEnabled(): boolean {
  return process.env.NEXT_PUBLIC_PHONE_OTP_PROVIDER !== 'firebase';
}

const TOKEN_KEY = (role: AuthRole) => `medichain_token_${role}`;
const EMAIL_LINK_KEY = 'medichain_firebase_email_link';
const memoryTokens: Record<AuthRole, string | null> = { patient: null, doctor: null };

let pendingConfirmation: ConfirmationResult | null = null;
let recaptchaVerifier: RecaptchaVerifier | null = null;
let recaptchaSeq = 0;

export function getStoredToken(role: AuthRole = 'patient'): string | null {
  if (typeof window === 'undefined') return memoryTokens[role];
  try {
    return window.sessionStorage.getItem(TOKEN_KEY(role)) ?? memoryTokens[role];
  } catch {
    return memoryTokens[role];
  }
}

export function setStoredToken(role: AuthRole, token: string): void {
  memoryTokens[role] = token;
  if (typeof window === 'undefined') return;
  try {
    window.sessionStorage.setItem(TOKEN_KEY(role), token);
  } catch {
    // ignore storage errors in restricted contexts
  }
}

export function clearStoredToken(role: AuthRole = 'patient'): void {
  memoryTokens[role] = null;
  if (typeof window === 'undefined') return;
  try {
    window.sessionStorage.removeItem(TOKEN_KEY(role));
  } catch {
    // ignore
  }
  if (isFirebaseConfigured()) {
    try {
      signOut(getFirebaseAuth()).catch(() => {});
    } catch {
      // ignore if firebase wasn't initialized yet
    }
  }
}

/** Reads an access_token returned in the URL hash by a Supabase email magic link redirect. */
export function consumeMagicLinkHash(role: AuthRole = 'patient'): string | null {
  if (typeof window === 'undefined' || !window.location.hash) return null;
  const params = new URLSearchParams(window.location.hash.replace(/^#/, ''));
  const token = params.get('access_token');
  if (!token) return null;
  setStoredToken(role, token);
  window.history.replaceState(null, '', window.location.pathname + window.location.search);
  return token;
}

/** Completes a Firebase email magic-link sign-in if the current URL carries an oobCode link. */
export async function completeEmailLinkSignIn(role: AuthRole = 'patient'): Promise<string | null> {
  if (typeof window === 'undefined' || !isFirebaseConfigured()) return null;
  const auth = getFirebaseAuth();
  const href = window.location.href;
  if (!isSignInWithEmailLink(auth, href)) return null;
  let email = window.localStorage.getItem(EMAIL_LINK_KEY);
  if (!email) {
    email = window.prompt('Confirm the email address you used for this sign-in link:') ?? '';
  }
  if (!email.trim()) return null;
  const cred = await signInWithEmailLink(auth, email.trim(), href);
  window.localStorage.removeItem(EMAIL_LINK_KEY);
  const idToken = await cred.user.getIdToken();
  setStoredToken(role, idToken);
  window.history.replaceState(null, '', window.location.pathname);
  return idToken;
}

function supabaseHeaders(): Record<string, string> {
  if (!SUPABASE_URL || !SUPABASE_ANON_KEY) {
    throw new Error('Auth provider is not configured. Configure Firebase (NEXT_PUBLIC_FIREBASE_*) or Supabase Auth.');
  }
  return {
    'Content-Type': 'application/json',
    apikey: SUPABASE_ANON_KEY,
  };
}

async function supabaseError(r: Response): Promise<string> {
  try {
    const body = await r.json();
    return body.error_description ?? body.msg ?? body.message ?? `Sign-in failed (${r.status})`;
  } catch {
    return `Sign-in failed (${r.status})`;
  }
}

export function resetPhoneRecaptcha(containerId = 'firebase-recaptcha-container'): void {
  if (recaptchaVerifier) {
    try {
      recaptchaVerifier.clear();
    } catch {
      // ignore cleanup error
    }
    recaptchaVerifier = null;
  }
  if (typeof document !== 'undefined') {
    const host = document.getElementById(containerId);
    if (host) host.innerHTML = '';
  }
}

function formatFirebasePhoneError(err: unknown): Error {
  const code = typeof err === 'object' && err !== null && 'code' in err ? String((err as { code: unknown }).code) : '';
  if (code === 'auth/invalid-phone-number') {
    return new Error('Enter a valid mobile number with country code, for example +919876543210.');
  }
  if (code === 'auth/too-many-requests') {
    return new Error('Too many SMS attempts. Please wait a minute before trying again.');
  }
  if (code === 'auth/billing-not-enabled') {
    return new Error('Firebase Phone SMS requires billing or a Firebase Console test phone number on this project.');
  }
  if (code === 'auth/captcha-check-failed' || code === 'auth/invalid-app-credential') {
    return new Error('reCAPTCHA verification failed. Please complete the reCAPTCHA check and try again.');
  }
  if (code === 'auth/invalid-verification-code' || code === 'auth/code-expired') {
    return new Error('Incorrect or expired SMS verification code. Check the 6-digit code or request a new one.');
  }
  return err instanceof Error ? err : new Error('Phone verification failed.');
}

function createFreshSlot(containerId: string): HTMLElement {
  let host = document.getElementById(containerId);
  if (!host) {
    host = document.createElement('div');
    host.id = containerId;
    document.body.appendChild(host);
  }
  host.innerHTML = '';
  const slot = document.createElement('div');
  slot.id = `fb-recaptcha-slot-${++recaptchaSeq}`;
  host.appendChild(slot);
  return slot;
}

/**
 * Renders a fresh visible reCAPTCHA v2 checkbox inside `containerId` (always using a brand-new
 * child node so Firebase never throws "reCAPTCHA has already been rendered in this element").
 */
export async function mountPhoneRecaptcha(
  containerId = 'firebase-recaptcha-container',
  callbacks?: { onVerified?: () => void; onExpired?: () => void }
): Promise<void> {
  if (typeof window === 'undefined' || !isFirebaseConfigured()) return;
  resetPhoneRecaptcha(containerId);
  const slot = createFreshSlot(containerId);
  const auth = getFirebaseAuth();
  const verifier = new RecaptchaVerifier(auth, slot, {
    size: 'normal',
    callback: () => callbacks?.onVerified?.(),
    'expired-callback': () => callbacks?.onExpired?.(),
    'error-callback': () => callbacks?.onExpired?.(),
  });
  recaptchaVerifier = verifier;
  try {
    await verifier.render();
  } catch (err) {
    resetPhoneRecaptcha(containerId);
    throw formatFirebasePhoneError(err);
  }
}

export async function sendPhoneOtp(phone: string, recaptchaContainerId = 'firebase-recaptcha-container'): Promise<void> {
  const normalizedPhone = phone.replace(/[\s()-]/g, '');
  if (isTwilioPhoneOtpEnabled()) {
    const r = await fetch(`${PHONE_API_URL}/auth/phone/send`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ phone: normalizedPhone }),
    });
    if (!r.ok) {
      let msg = `Could not send SMS OTP (${r.status})`;
      try {
        msg = (await r.json()).error?.message ?? msg;
      } catch {
        // ignore JSON parse failure
      }
      throw new Error(msg);
    }
    return;
  }
  if (isFirebaseConfigured()) {
    void initFirebaseAnalytics();
    const auth = getFirebaseAuth();
    let verifier = recaptchaVerifier;
    if (!verifier) {
      resetPhoneRecaptcha(recaptchaContainerId);
      const slot = createFreshSlot(recaptchaContainerId);
      verifier = new RecaptchaVerifier(auth, slot, { size: 'invisible' });
      recaptchaVerifier = verifier;
    }
    try {
      pendingConfirmation = await signInWithPhoneNumber(auth, normalizedPhone, verifier);
      return;
    } catch (err) {
      resetPhoneRecaptcha(recaptchaContainerId);
      throw formatFirebasePhoneError(err);
    }
  }
  const r = await fetch(`${SUPABASE_URL}/auth/v1/otp`, {
    method: 'POST',
    headers: supabaseHeaders(),
    body: JSON.stringify({ phone: normalizedPhone }),
  });
  if (!r.ok) throw new Error(await supabaseError(r));
}

export async function verifyPhoneOtp(phone: string, token: string, role: AuthRole = 'patient'): Promise<string> {
  const normalizedPhone = phone.replace(/[\s()-]/g, '');
  if (isTwilioPhoneOtpEnabled()) {
    const r = await fetch(`${PHONE_API_URL}/auth/phone/verify`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ phone: normalizedPhone, code: token.trim() }),
    });
    if (!r.ok) {
      let msg = `Verification failed (${r.status})`;
      try {
        msg = (await r.json()).error?.message ?? msg;
      } catch {
        // ignore JSON parse failure
      }
      throw new Error(msg);
    }
    const data = await r.json();
    const accessToken = data.access_token as string | undefined;
    if (!accessToken) throw new Error('Verification succeeded, but no session token was returned.');
    resetPhoneRecaptcha();
    setStoredToken(role, accessToken);
    return accessToken;
  }
  if (isFirebaseConfigured()) {
    if (!pendingConfirmation) {
      throw new Error('Request an SMS verification code first.');
    }
    try {
      const cred = await pendingConfirmation.confirm(token);
      pendingConfirmation = null;
      resetPhoneRecaptcha();
      const idToken = await cred.user.getIdToken();
      setStoredToken(role, idToken);
      return idToken;
    } catch (err) {
      throw formatFirebasePhoneError(err);
    }
  }
  const r = await fetch(`${SUPABASE_URL}/auth/v1/verify`, {
    method: 'POST',
    headers: supabaseHeaders(),
    body: JSON.stringify({ phone, token, type: 'sms' }),
  });
  if (!r.ok) throw new Error(await supabaseError(r));
  const data = await r.json();
  const accessToken = data.access_token as string | undefined;
  if (!accessToken) throw new Error('Verification succeeded, but no session token was returned.');
  setStoredToken(role, accessToken);
  return accessToken;
}

export async function sendEmailOtp(email: string, redirectTo?: string): Promise<void> {
  if (isFirebaseConfigured()) {
    void initFirebaseAnalytics();
    const auth = getFirebaseAuth();
    const targetUrl = redirectTo || (typeof window !== 'undefined' ? window.location.href.split('#')[0] : 'http://localhost:3000/dashboard');
    await sendSignInLinkToEmail(auth, email, { url: targetUrl, handleCodeInApp: true });
    if (typeof window !== 'undefined') {
      window.localStorage.setItem(EMAIL_LINK_KEY, email);
    }
    return;
  }
  const r = await fetch(`${SUPABASE_URL}/auth/v1/otp`, {
    method: 'POST',
    headers: supabaseHeaders(),
    body: JSON.stringify({
      email,
      ...(redirectTo ? { options: { emailRedirectTo: redirectTo } } : {}),
    }),
  });
  if (!r.ok) throw new Error(await supabaseError(r));
}

export async function verifyEmailOtp(email: string, token: string, role: AuthRole = 'patient'): Promise<string> {
  if (isFirebaseConfigured()) {
    throw new Error('Open the sign-in link sent to your email, or use Email & password below.');
  }
  const r = await fetch(`${SUPABASE_URL}/auth/v1/verify`, {
    method: 'POST',
    headers: supabaseHeaders(),
    body: JSON.stringify({ email, token, type: 'email' }),
  });
  if (!r.ok) throw new Error(await supabaseError(r));
  const data = await r.json();
  const accessToken = data.access_token as string | undefined;
  if (!accessToken) throw new Error('Verification succeeded, but no session token was returned.');
  setStoredToken(role, accessToken);
  return accessToken;
}

export async function signInWithEmailPassword(email: string, password: string, role: AuthRole = 'patient', createAccount = false): Promise<string> {
  void initFirebaseAnalytics();
  const auth = getFirebaseAuth();
  const cred = createAccount
    ? await createUserWithEmailAndPassword(auth, email, password)
    : await signInWithEmailAndPassword(auth, email, password);
  const idToken = await cred.user.getIdToken();
  setStoredToken(role, idToken);
  return idToken;
}

export async function signInWithGoogle(role: AuthRole = 'patient'): Promise<string> {
  void initFirebaseAnalytics();
  const auth = getFirebaseAuth();
  const provider = new GoogleAuthProvider();
  const cred = await signInWithPopup(auth, provider);
  const idToken = await cred.user.getIdToken();
  setStoredToken(role, idToken);
  return idToken;
}
