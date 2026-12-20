"""Frontend application configuration."""

import os


class FrontendSettings:
    """Frontend settings loaded from environment variables."""

    APP_NAME = "Enterprise Multi-Agent AI Platform"

    API_BASE_URL = os.getenv(
        "FRONTEND_API_URL",
        "http://127.0.0.1:8000/api/v1",
    ).rstrip("/")

    API_TIMEOUT = float(
        os.getenv("FRONTEND_API_TIMEOUT", "60")
    )

    PAGE_TITLE = "Enterprise AI Platform"
    PAGE_ICON = "🤖"
    LAYOUT = "wide"

    @classmethod
    def validate(cls) -> None:
        if not cls.API_BASE_URL.startswith(("http://", "https://")):
            raise ValueError(
                "FRONTEND_API_URL must be an HTTP or HTTPS URL."
            )

        if cls.API_TIMEOUT <= 0:
            raise ValueError(
                "FRONTEND_API_TIMEOUT must be positive."
            )


settings = FrontendSettings()
settings.validate()