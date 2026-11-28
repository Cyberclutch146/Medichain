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

const TOKEN_KEY = (role: AuthRole) => `medichain_token_${role}`;
const EMAIL_LINK_KEY = 'medichain_firebase_email_link';
const memoryTokens: Record<AuthRole, string | null> = { patient: null, doctor: null };

let pendingConfirmation: ConfirmationResult | null = null;
let recaptchaVerifier: RecaptchaVerifier | null = null;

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

function getOrCreateRecaptcha(containerId = 'firebase-recaptcha-container'): RecaptchaVerifier {
  if (typeof window === 'undefined') {
    throw new Error('Phone verification requires a browser window.');
  }
  if (recaptchaVerifier) {
    try {
      recaptchaVerifier.clear();
    } catch {
      // ignore cleanup error
    }
    recaptchaVerifier = null;
  }
  let el = document.getElementById(containerId);
  if (!el) {
    el = document.createElement('div');
    el.id = containerId;
    document.body.appendChild(el);
  }
  recaptchaVerifier = new RecaptchaVerifier(getFirebaseAuth(), el, { size: 'invisible' });
  return recaptchaVerifier;
}

export async function sendPhoneOtp(phone: string, recaptchaContainerId?: string): Promise<void> {
  if (isFirebaseConfigured()) {
    void initFirebaseAnalytics();
    const auth = getFirebaseAuth();
    const verifier = getOrCreateRecaptcha(recaptchaContainerId);
    pendingConfirmation = await signInWithPhoneNumber(auth, phone, verifier);
    return;
  }
  const r = await fetch(`${SUPABASE_URL}/auth/v1/otp`, {
    method: 'POST',
    headers: supabaseHeaders(),
    body: JSON.stringify({ phone }),
  });
  if (!r.ok) throw new Error(await supabaseError(r));
}

export async function verifyPhoneOtp(phone: string, token: string, role: AuthRole = 'patient'): Promise<string> {
  if (isFirebaseConfigured()) {
    if (!pendingConfirmation) {
      throw new Error('Request a verification code first.');
    }
    const cred = await pendingConfirmation.confirm(token);
    pendingConfirmation = null;
    const idToken = await cred.user.getIdToken();
    setStoredToken(role, idToken);
    return idToken;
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
