
"""Tests for application configuration."""

import pytest
from pydantic import ValidationError

from src.core.config import Settings


def test_default_settings():
    settings = Settings(_env_file=None)

    assert settings.app_name == (
        "Enterprise Multi-Agent AI Automation Platform"
    )
    assert settings.app_env == "development"
    assert settings.debug is True


def test_custom_settings():
    settings = Settings(
        _env_file=None,
        app_name="Test Application",
        app_env="testing",
        debug=False,
        log_level="DEBUG",
    )

    assert settings.app_name == "Test Application"
    assert settings.app_env == "testing"
    assert settings.debug is False
    assert settings.log_level == "DEBUG"


def test_api_prefix_validation():
    settings = Settings(
        _env_file=None,
        api_v1_prefix="api/v1/",
    )

    assert settings.api_v1_prefix == "/api/v1"


def test_invalid_api_prefix():
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            api_v1_prefix="/",
        )


def test_invalid_log_filename():
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            log_file="../application.log",
        )


def test_production_rejects_debug():
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            app_env="production",
            debug=True,
        )


def test_production_rejects_wildcard_cors():
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            app_env="production",
            debug=False,
            cors_origins=["*"],
        )


def test_cors_origins_are_normalized():
    settings = Settings(
        _env_file=None,
        cors_origins=[
            "http://localhost:8501/",
            "http://localhost:8501",
        ],
    )

    assert settings.cors_origins == [
        "http://localhost:8501"
    ]
