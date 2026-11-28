import { describe, expect, it, vi, afterEach } from 'vitest';

describe('firebase config', () => {
  afterEach(() => {
    vi.unstubAllEnvs();
    vi.resetModules();
  });

  it('reports configured when NEXT_PUBLIC_FIREBASE_* values are set', async () => {
    vi.stubEnv('NEXT_PUBLIC_FIREBASE_API_KEY', 'test-key');
    vi.stubEnv('NEXT_PUBLIC_FIREBASE_AUTH_DOMAIN', 'medichain-d9369.firebaseapp.com');
    vi.stubEnv('NEXT_PUBLIC_FIREBASE_PROJECT_ID', 'medichain-d9369');
    vi.stubEnv('NEXT_PUBLIC_FIREBASE_APP_ID', '1:828134425868:web:test');
    const mod = await import('./firebase');
    expect(mod.isFirebaseConfigured()).toBe(true);
    expect(mod.FIREBASE_CONFIG.projectId).toBe('medichain-d9369');
  });
});
