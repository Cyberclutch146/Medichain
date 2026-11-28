export type AuthRole = 'patient' | 'doctor';

export const SUPABASE_URL = (process.env.NEXT_PUBLIC_SUPABASE_URL ?? '').replace(/\/$/, '');
export const SUPABASE_ANON_KEY = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY ?? '';
export const DEV_LOGIN_ENABLED = process.env.NEXT_PUBLIC_DEV_LOGIN === 'true';

const TOKEN_KEY = (role: AuthRole) => `medichain_token_${role}`;
const memoryTokens: Record<AuthRole, string | null> = { patient: null, doctor: null };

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

function supabaseHeaders(): Record<string, string> {
  if (!SUPABASE_URL || !SUPABASE_ANON_KEY) {
    throw new Error('Supabase Auth is not configured. Set NEXT_PUBLIC_SUPABASE_URL and NEXT_PUBLIC_SUPABASE_ANON_KEY.');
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

export async function sendPhoneOtp(phone: string): Promise<void> {
  const r = await fetch(`${SUPABASE_URL}/auth/v1/otp`, {
    method: 'POST',
    headers: supabaseHeaders(),
    body: JSON.stringify({ phone }),
  });
  if (!r.ok) throw new Error(await supabaseError(r));
}

export async function verifyPhoneOtp(phone: string, token: string, role: AuthRole = 'patient'): Promise<string> {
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
