from datetime import timedelta

from jose import jwt

from app.config import settings
from app.utils.auth import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


def test_hash_is_not_plaintext_and_verifies():
    hashed = hash_password("Secret123")
    assert hashed != "Secret123"
    assert verify_password("Secret123", hashed)


def test_wrong_password_rejected():
    assert not verify_password("nope", hash_password("Secret123"))


def test_hashes_are_salted():
    assert hash_password("Secret123") != hash_password("Secret123")


def test_malformed_hash_or_overlong_password_is_false_not_error():
    assert not verify_password("x", "not-a-hash")
    assert not verify_password("x" * 100, hash_password("x"))


def test_token_roundtrip():
    assert decode_access_token(create_access_token(42)) == 42


def test_expired_token_rejected():
    token = create_access_token(1, expires_delta=timedelta(seconds=-1))
    assert decode_access_token(token) is None


def test_garbage_token_rejected():
    assert decode_access_token("not.a.jwt") is None


def test_token_signed_with_other_secret_rejected():
    forged = jwt.encode({"sub": "1"}, "other-secret", algorithm=settings.JWT_ALGORITHM)
    assert decode_access_token(forged) is None


def test_token_without_sub_rejected():
    token = jwt.encode({"x": 1}, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
    assert decode_access_token(token) is None
