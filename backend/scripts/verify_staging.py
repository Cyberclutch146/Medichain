"""Pre-flight verification for staging/production environment variables (C5)."""

from __future__ import annotations

import base64
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.core.config import Settings  # noqa: E402


def validate_staging_settings(s: Settings) -> list[str]:
    """Return human-readable problems if `s` is not safe for hosted staging."""
    errors: list[str] = []
    if s.dev_login:
        errors.append("DEV_LOGIN must be false in staging/production.")
    if "sqlite" in s.database_url.lower():
        errors.append("DATABASE_URL must point to Postgres (Supabase), not SQLite.")
    if not (s.firebase_project_id or s.supabase_url or s.supabase_jwt_secret):
        errors.append("Set FIREBASE_PROJECT_ID, SUPABASE_URL (JWKS), or SUPABASE_JWT_SECRET for JWT verification.")
    if not s.master_kek:
        errors.append("MASTER_KEK must be set (32 random bytes, base64-encoded).")
    else:
        try:
            raw = base64.b64decode(s.master_kek)
            if len(raw) != 32:
                errors.append("MASTER_KEK must decode to exactly 32 bytes.")
        except Exception:
            errors.append("MASTER_KEK is not valid base64.")
    if s.twilio_account_sid and not s.phone_otp_secret:
        errors.append("PHONE_OTP_SECRET must be set for Twilio phone sign-in (random, and not MASTER_KEK).")
    if not s.supabase_service_key:
        errors.append("SUPABASE_SERVICE_KEY must be set for encrypted storage & admin role updates.")
    if s.chain_rpc_url == "memory":
        errors.append("CHAIN_RPC_URL must point to Polygon Amoy RPC, not memory.")
    if not (s.chain_rpc_url and s.relayer_private_key and s.registry_address):
        errors.append("CHAIN_RPC_URL, RELAYER_PRIVATE_KEY, and REGISTRY_ADDRESS must all be set.")
    return errors


if __name__ == "__main__":
    problems = validate_staging_settings(Settings())
    if problems:
        for p in problems:
            print(f"[FAIL] {p}")
        sys.exit(1)
    print("[OK] Staging configuration passed pre-flight checks.")
