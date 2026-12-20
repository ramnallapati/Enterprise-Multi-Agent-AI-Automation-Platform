
"""Centralized application configuration using Pydantic Settings."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import (
    Field,
    field_validator,
    model_validator,
)
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application-wide configuration and validation."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
        validate_default=True,
    )

    # Application
    app_name: str = "Enterprise Multi-Agent AI Automation Platform"
    app_version: str = "0.1.0"

    app_env: Literal[
        "development",
        "testing",
        "staging",
        "production",
    ] = "development"

    debug: bool = True

    # API
    api_v1_prefix: str = "/api/v1"

    # Logging
    log_level: str = "INFO"
    log_format: Literal["text", "json", "console"] = "console"
    log_dir: Path = Path("logs")
    log_file: str = "application.log"

    # CORS
    cors_origins: list[str] = Field(
        default_factory=lambda: [
            "http://localhost:8501",
            "http://127.0.0.1:8501",
        ]
    )

    # Database
    database_url: str = "sqlite:///./automation.db"

    # Redis
    redis_url: str = "redis://localhost:6379/0"

    # LLM
    llm_provider: str = "groq"
    llm_model: str = "openai/gpt-oss-120b"
    llm_api_key: str | None = None
    
    llm_base_url: str | None = None
    llm_timeout_seconds: float = 60.0
    llm_temperature: float = 0.3
    llm_max_tokens: int = 2000

    @field_validator("api_v1_prefix")
    @classmethod
    def validate_api_prefix(cls, value: str) -> str:
        """Normalize API prefix and reject an empty root prefix."""

        value = value.strip().strip("/")

        if not value:
            raise ValueError("API prefix cannot be empty")

        return f"/{value}"

    @field_validator("log_level")
    @classmethod
    def validate_log_level(cls, value: str) -> str:
        """Validate logging level."""

        allowed_levels = {
            "DEBUG",
            "INFO",
            "WARNING",
            "ERROR",
            "CRITICAL",
        }

        value = value.upper()

        if value not in allowed_levels:
            raise ValueError(
                f"Invalid log level: {value}"
            )

        return value

    @field_validator("log_file")
    @classmethod
    def validate_log_file(cls, value: str) -> str:
        """Reject absolute paths and directory traversal."""

        path = Path(value)

        if (
            not value.strip()
            or path.is_absolute()
            or ".." in path.parts
            or path.name != value
        ):
            raise ValueError(
                "Log file must be a filename without directory traversal"
            )

        return value

    @field_validator("cors_origins")
    @classmethod
    def normalize_cors_origins(
        cls,
        origins: list[str],
    ) -> list[str]:
        """Remove trailing slashes and duplicate origins."""

        normalized = []

        for origin in origins:
            origin = origin.strip().rstrip("/")

            if origin and origin not in normalized:
                normalized.append(origin)

        return normalized

    @model_validator(mode="after")
    def validate_production_settings(self):
        """Enforce production security requirements."""

        if self.app_env == "production":
            if self.debug:
                raise ValueError(
                    "Debug mode must be disabled in production"
                )

            if "*" in self.cors_origins:
                raise ValueError(
                    "Wildcard CORS origins are not allowed in production"
                )

        return self


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings."""

    return Settings()
