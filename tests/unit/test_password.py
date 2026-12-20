"""Tests for Argon2 password hashing."""

from src.core.password import hash_password, verify_password


def test_password_hash_is_not_plain_text():
    password = "StrongPassword123!"

    hashed = hash_password(password)

    assert hashed != password
    assert hashed.startswith("$argon2")


def test_correct_password_verification():
    password = "StrongPassword123!"
    hashed = hash_password(password)

    assert verify_password(password, hashed) is True


def test_incorrect_password_verification():
    hashed = hash_password("StrongPassword123!")

    assert verify_password("WrongPassword123!", hashed) is False


def test_empty_password_verification():
    assert verify_password("", "some-hash") is False


def test_empty_password_cannot_be_hashed():
    import pytest

    with pytest.raises(ValueError):
        hash_password("")