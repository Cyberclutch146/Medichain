"""Firebase Auth ID token verification and UID-to-UUID mapping tests."""

import time
import uuid

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa

from app.core import security
from app.core.config import get_settings

from .conftest import auth

pytestmark = pytest.mark.anyio


class _FakeSigningKey:
    def __init__(self, key):
        self.key = key


class _FakeJWKClient:
    def __init__(self, public_key):
        self._key = public_key

    def get_signing_key_from_jwt(self, _token: str):
        return _FakeSigningKey(self._key)


def _firebase_keypair():
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    return private_key, private_key.public_key()


def _sign_firebase_jwt(private_key, project_id: str, **overrides) -> str:
    now = int(time.time())
    payload = {
        "iss": f"https://securetoken.google.com/{project_id}",
        "aud": project_id,
        "auth_time": now - 5,
        "user_id": overrides.get("sub", "firebaseUid123456"),
        "sub": overrides.get("sub", "firebaseUid123456"),
        "iat": now,
        "exp": now + 3600,
        "phone_number": "+919876543210",
        "email": "asha.fb@example.com",
        "name": "Asha Verma",
        "firebase": {"sign_in_provider": "phone"},
        **overrides,
    }
    return jwt.encode(payload, private_key, algorithm="RS256", headers={"kid": "test-kid-1"})


async def test_firebase_rs256_token_maps_uid_deterministically_and_syncs_profile(client, monkeypatch):
    priv, pub = _firebase_keypair()
    monkeypatch.setenv("FIREBASE_PROJECT_ID", "medichain-d9369")
    get_settings.cache_clear()
    monkeypatch.setattr(security, "_firebase_jwks", lambda: _FakeJWKClient(pub))

    try:
        tok1 = _sign_firebase_jwt(priv, "medichain-d9369", sub="fbUserAlpha01")
        r1 = await client.post("/api/v1/auth/session/exchange", headers=auth(tok1))
        assert r1.status_code == 200, r1.text
        u1 = r1.json()
        assert uuid.UUID(u1["id"])  # mapped deterministically to UUID
        assert u1["role"] == "patient"
        assert u1["phone"] == "+919876543210"
        assert u1["email"] == "asha.fb@example.com"
        assert u1["full_name"] == "Asha Verma"

        # Same Firebase UID always resolves to the same backend user row
        tok2 = _sign_firebase_jwt(priv, "medichain-d9369", sub="fbUserAlpha01")
        r2 = await client.post("/api/v1/auth/session/exchange", headers=auth(tok2))
        assert r2.status_code == 200
        assert r2.json()["id"] == u1["id"]

        # Wrong project audience is rejected
        bad_aud = _sign_firebase_jwt(priv, "other-project", iss="https://securetoken.google.com/medichain-d9369")
        assert (await client.post("/api/v1/auth/session/exchange", headers=auth(bad_aud))).status_code == 401
    finally:
        monkeypatch.delenv("FIREBASE_PROJECT_ID", raising=False)
        get_settings.cache_clear()
