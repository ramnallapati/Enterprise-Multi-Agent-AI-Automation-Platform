"""Tests for JWT token management."""

import pytest

from src.core.auth_config import get_auth_settings
from src.core.tokens import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_refresh_token,
)


@pytest.fixture(autouse=True)
def configure_auth(monkeypatch):
    monkeypatch.setenv(
        "JWT_SECRET_KEY",
        "test-secret-key-that-is-long-enough-for-testing",
    )
    monkeypatch.setenv("JWT_ALGORITHM", "HS256")
    get_auth_settings.cache_clear()

    yield

    get_auth_settings.cache_clear()


def test_access_token_creation():
    token = create_access_token(
        user_id="user-123",
        tenant_id="tenant-123",
        role="admin",
    )

    assert isinstance(token, str)
    assert len(token) > 20


def test_access_token_decoding():
    token = create_access_token(
        user_id="user-123",
        tenant_id="tenant-123",
        role="admin",
    )

    payload = decode_token(token, "access")

    assert payload["sub"] == "user-123"
    assert payload["tenant_id"] == "tenant-123"
    assert payload["role"] == "admin"
    assert payload["type"] == "access"


def test_refresh_token_creation():
    token, expires_at = create_refresh_token(
        user_id="user-123",
        tenant_id="tenant-123",
    )

    assert isinstance(token, str)
    assert expires_at is not None


def test_refresh_token_decoding():
    token, _ = create_refresh_token(
        user_id="user-123",
        tenant_id="tenant-123",
    )

    payload = decode_token(token, "refresh")

    assert payload["sub"] == "user-123"
    assert payload["type"] == "refresh"


def test_wrong_token_type_is_rejected():
    token = create_access_token(
        user_id="user-123",
        tenant_id="tenant-123",
        role="admin",
    )

    with pytest.raises(ValueError):
        decode_token(token, "refresh")


def test_refresh_token_hashing():
    token = "sample-refresh-token"

    first_hash = hash_refresh_token(token)
    second_hash = hash_refresh_token(token)

    assert first_hash == second_hash
    assert len(first_hash) == 64
    assert first_hash != token