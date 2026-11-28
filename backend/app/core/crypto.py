"""AES-256-GCM envelope encryption (Tech Spec §5): a fresh data key (DEK) per file, wrapped
with the key-encryption key (KEK). GCM authenticates, so a wrong key or a flipped bit raises
InvalidTag instead of returning garbage."""

import base64
import os
import uuid

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.db.models import User, UserKey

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


async def get_patient_kek(db: AsyncSession, patient_id: uuid.UUID) -> bytes:
    """Unwrap the per-patient KEK using MASTER_KEK; raises if missing or shredded."""
    row = await db.get(UserKey, patient_id)
    if row is None:
        raise RuntimeError("Patient key is missing or has been destroyed")
    return unwrap_key(master_kek(), row.kek_enc)


async def ensure_patient_kek(db: AsyncSession, patient_id: uuid.UUID) -> bytes:
    """Return the patient's KEK, creating and wrapping a fresh 256-bit key on first use."""
    user = await db.get(User, patient_id)
    if user is not None and user.deleted_at is not None:
        raise RuntimeError("Cannot issue key for a deleted account")
    row = await db.get(UserKey, patient_id)
    if row is not None:
        return unwrap_key(master_kek(), row.kek_enc)
    kek = generate_key()
    db.add(UserKey(user_id=patient_id, kek_enc=wrap_key(master_kek(), kek)))
    await db.flush()
    return kek


async def rewrap_patient_keys(db: AsyncSession, old: bytes, new: bytes) -> int:
    """MASTER_KEK rotation: re-wrap every per-patient KEK from `old` to `new`. Every key is
    unwrapped before any row changes, so a wrong `old` key changes nothing. The caller commits."""
    rows = (await db.scalars(select(UserKey))).all()
    keks = [unwrap_key(old, row.kek_enc) for row in rows]  # InvalidTag here on a wrong old key
    for row, kek in zip(rows, keks):
        row.kek_enc = wrap_key(new, kek)
    return len(rows)
