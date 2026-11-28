import { afterEach, describe, expect, it, vi } from 'vitest';
import { getStoredToken, sendPhoneOtp, verifyPhoneOtp } from './auth';

describe('twilio phone auth client', () => {
  afterEach(() => {
    vi.unstubAllEnvs();
    vi.restoreAllMocks();
  });

  it('calls backend /auth/phone/send and /auth/phone/verify when NEXT_PUBLIC_PHONE_OTP_PROVIDER=twilio', async () => {
    vi.stubEnv('NEXT_PUBLIC_PHONE_OTP_PROVIDER', 'twilio');
    const fetchMock = vi
      .spyOn(globalThis, 'fetch')
      .mockResolvedValueOnce(new Response(JSON.stringify({ sent: true, phone: '+917439033504', expires_in_seconds: 600 }), { status: 200 }))
      .mockResolvedValueOnce(new Response(JSON.stringify({ access_token: 'twilio-jwt-token', token_type: 'bearer' }), { status: 200 }));

    await sendPhoneOtp('+91 74390 33504');
    expect(fetchMock).toHaveBeenNthCalledWith(
      1,
      'http://localhost:8000/api/v1/auth/phone/send',
      expect.objectContaining({ method: 'POST', body: JSON.stringify({ phone: '+917439033504' }) })
    );

    const tok = await verifyPhoneOtp('+917439033504', '654321', 'patient');
    expect(tok).toBe('twilio-jwt-token');
    expect(getStoredToken('patient')).toBe('twilio-jwt-token');
  });
});
