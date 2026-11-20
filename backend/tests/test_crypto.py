import os

import pytest
from cryptography.exceptions import InvalidTag

from app.core import crypto


def test_file_roundtrip_and_wrapped_key():
    kek = os.urandom(32)
    dek = crypto.generate_key()
    ciphertext, iv = crypto.encrypt(dek, b"%PDF-1.7 lab report")
    assert b"lab report" not in ciphertext
    wrapped = crypto.wrap_key(kek, dek)
    assert crypto.decrypt(crypto.unwrap_key(kek, wrapped), ciphertext, iv) == b"%PDF-1.7 lab report"


def test_wrong_key_or_tampering_fails_loudly():
    dek = crypto.generate_key()
    ciphertext, iv = crypto.encrypt(dek, b"report")
    with pytest.raises(InvalidTag):
        crypto.decrypt(crypto.generate_key(), ciphertext, iv)
    with pytest.raises(InvalidTag):
        crypto.decrypt(dek, bytes([ciphertext[0] ^ 1]) + ciphertext[1:], iv)
    with pytest.raises(InvalidTag):
        crypto.unwrap_key(os.urandom(32), crypto.wrap_key(os.urandom(32), dek))


def test_every_encryption_uses_a_fresh_iv():
    dek = crypto.generate_key()
    assert crypto.encrypt(dek, b"same")[1] != crypto.encrypt(dek, b"same")[1]
