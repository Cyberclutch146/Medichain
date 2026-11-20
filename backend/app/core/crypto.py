"""AES-256-GCM envelope encryption (Tech Spec §5): a fresh data key (DEK) per file, wrapped
with the key-encryption key (KEK). GCM authenticates, so a wrong key or a flipped bit raises
InvalidTag instead of returning garbage."""

import base64
import os

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from app.core.config import get_settings

IV_BYTES = 12


def generate_key() -> bytes:
    return AESGCM.generate_key(bit_length=256)


def encrypt(key: bytes, plaintext: bytes) -> tuple[bytes, bytes]:
    iv = os.urandom(IV_BYTES)
    return AESGCM(key).encrypt(iv, plaintext, None), iv


def decrypt(key: bytes, ciphertext: bytes, iv: bytes) -> bytes:
    return AESGCM(key).decrypt(iv, ciphertext, None)


def wrap_key(kek: bytes, key: bytes) -> bytes:
    """IV prefixed to the wrapped key, so one column holds everything needed to unwrap it."""
    ciphertext, iv = encrypt(kek, key)
    return iv + ciphertext


def unwrap_key(kek: bytes, wrapped: bytes) -> bytes:
    return decrypt(kek, wrapped[IV_BYTES:], wrapped[:IV_BYTES])


def master_kek() -> bytes:
    raw = get_settings().master_kek
    key = base64.b64decode(raw) if raw else b""
    if len(key) != 32:
        raise RuntimeError("MASTER_KEK must be 32 bytes, base64-encoded")
    return key
