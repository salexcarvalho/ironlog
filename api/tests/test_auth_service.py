"""Unit tests for app.services.auth_service — JWT and password helpers."""

from __future__ import annotations

import time
from datetime import datetime, timedelta, timezone

import pytest
from jose import jwt

from app.core.config import settings
from app.services.auth_service import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)


class TestPasswordHashing:
    """Tests for bcrypt password hashing utilities."""

    def test_hash_password_returns_string(self):
        hashed = hash_password("mySecret123!")
        assert isinstance(hashed, str)
        assert len(hashed) > 20

    def test_hash_is_not_plaintext(self):
        password = "neverStorePlaintext"
        hashed = hash_password(password)
        assert hashed != password

    def test_verify_correct_password(self):
        password = "correctHorse123"
        hashed = hash_password(password)
        assert verify_password(password, hashed) is True

    def test_verify_wrong_password(self):
        hashed = hash_password("originalPassword")
        assert verify_password("wrongPassword", hashed) is False

    def test_same_password_produces_different_hashes(self):
        """bcrypt uses a random salt — identical passwords hash differently."""
        password = "samePassword"
        hash1 = hash_password(password)
        hash2 = hash_password(password)
        assert hash1 != hash2
        # But both should verify correctly
        assert verify_password(password, hash1) is True
        assert verify_password(password, hash2) is True

    def test_empty_password_can_be_hashed(self):
        """Edge case: empty string should be hashable and verifiable."""
        hashed = hash_password("")
        assert verify_password("", hashed) is True
        assert verify_password("notempty", hashed) is False


class TestAccessToken:
    """Tests for create_access_token / decode_token."""

    def test_create_access_token_returns_string(self):
        token = create_access_token({"sub": "usr_123"})
        assert isinstance(token, str)
        assert len(token) > 0

    def test_access_token_contains_sub(self):
        token = create_access_token({"sub": "usr_abc"})
        payload = decode_token(token)
        assert payload is not None
        assert payload["sub"] == "usr_abc"

    def test_access_token_has_type_access(self):
        token = create_access_token({"sub": "usr_xyz"})
        payload = decode_token(token)
        assert payload is not None
        assert payload["type"] == "access"

    def test_access_token_has_expiry(self):
        token = create_access_token({"sub": "usr_exp"})
        payload = decode_token(token)
        assert payload is not None
        assert "exp" in payload

    def test_access_token_expiry_is_in_future(self):
        token = create_access_token({"sub": "usr_future"})
        payload = decode_token(token)
        assert payload is not None
        now = int(datetime.now(timezone.utc).timestamp())
        assert payload["exp"] > now

    def test_access_token_extra_claims_preserved(self):
        token = create_access_token({"sub": "usr_claims", "role": "admin"})
        payload = decode_token(token)
        assert payload is not None
        assert payload["role"] == "admin"


class TestRefreshToken:
    """Tests for create_refresh_token."""

    def test_refresh_token_has_type_refresh(self):
        token = create_refresh_token({"sub": "usr_ref"})
        payload = decode_token(token)
        assert payload is not None
        assert payload["type"] == "refresh"

    def test_refresh_token_longer_lived_than_access(self):
        access = create_access_token({"sub": "usr_lt"})
        refresh = create_refresh_token({"sub": "usr_lt"})

        access_payload = decode_token(access)
        refresh_payload = decode_token(refresh)

        assert access_payload is not None
        assert refresh_payload is not None
        assert refresh_payload["exp"] > access_payload["exp"]

    def test_refresh_token_sub_matches(self):
        token = create_refresh_token({"sub": "usr_match"})
        payload = decode_token(token)
        assert payload is not None
        assert payload["sub"] == "usr_match"


class TestDecodeToken:
    """Tests for decode_token edge cases."""

    def test_returns_none_for_garbage_string(self):
        assert decode_token("not.a.valid.jwt") is None

    def test_returns_none_for_empty_string(self):
        assert decode_token("") is None

    def test_returns_none_for_expired_token(self):
        """Manually craft a token that expired 1 second ago."""
        past = datetime.now(timezone.utc) - timedelta(seconds=1)
        to_encode = {"sub": "usr_old", "exp": past, "type": "access"}
        expired_token = jwt.encode(to_encode, settings.secret_key, algorithm=settings.algorithm)
        assert decode_token(expired_token) is None

    def test_returns_none_for_wrong_secret(self):
        """Token signed with a different key must not decode."""
        to_encode = {"sub": "usr_bad", "type": "access"}
        token = jwt.encode(to_encode, "wrong-secret-key", algorithm=settings.algorithm)
        assert decode_token(token) is None

    def test_valid_token_round_trips(self):
        token = create_access_token({"sub": "usr_roundtrip"})
        payload = decode_token(token)
        assert payload is not None
        assert payload["sub"] == "usr_roundtrip"
