"""Unified enterprise integration service."""

import os
from typing import Any
from dotenv import load_dotenv
load_dotenv()

from src.integrations.database_connector import DatabaseConnector
from src.integrations.email_client import EmailClient
from src.integrations.exceptions import (
    IntegrationNotConfiguredError,
)
from src.integrations.http_client import ExternalAPIClient
from src.integrations.models import IntegrationResult
from src.integrations.registry import IntegrationRegistry


class IntegrationService:
    """Coordinate external API, email, and database integrations."""

    def __init__(
        self,
        registry: IntegrationRegistry | None = None,
    ) -> None:
        self.registry = registry or IntegrationRegistry()

    @classmethod
    def from_environment(cls) -> "IntegrationService":
        """Build configured integrations from environment variables."""

        service = cls()

        api_url = os.getenv("EXTERNAL_API_BASE_URL")
        api_key = os.getenv("EXTERNAL_API_KEY")

        if api_url:
            service.register_external_api(
                ExternalAPIClient(
                    base_url=api_url,
                    api_key=api_key,
                    timeout=float(
                        os.getenv("INTEGRATION_HTTP_TIMEOUT", "30")
                    ),
                )
            )

        smtp_host = os.getenv("SMTP_HOST")

        if smtp_host:
            service.register_email(
                EmailClient(
                    host=smtp_host,
                    port=int(os.getenv("SMTP_PORT", "587")),
                    username=os.getenv("SMTP_USERNAME"),
                    password=os.getenv("SMTP_PASSWORD"),
                    sender=os.environ.get("SMTP_SENDER", ""),
                    use_ssl=os.getenv(
                        "SMTP_USE_SSL", "false"
                    ).lower() == "true",
                    use_tls=os.getenv(
                        "SMTP_USE_TLS", "true"
                    ).lower() == "true",
                )
            )

        database_url = os.getenv("INTEGRATION_DATABASE_URL")

        if database_url:
            service.register_database(
                DatabaseConnector(
                    database_url=database_url,
                    max_rows=int(
                        os.getenv("INTEGRATION_DATABASE_MAX_ROWS", "500")
                    ),
                )
            )

        return service

    def register_external_api(
        self,
        client: ExternalAPIClient,
    ) -> None:
        self.registry.register(
            "external_api",
            client,
            category="api",
            description="Configured external REST API.",
        )

    def register_email(self, client: EmailClient) -> None:
        self.registry.register(
            "email",
            client,
            category="communication",
            description="SMTP email delivery.",
        )

    def register_database(
        self,
        connector: DatabaseConnector,
    ) -> None:
        self.registry.register(
            "database",
            connector,
            category="database",
            description="Read-only SQL database connector.",
        )

    def list_integrations(self) -> list[dict]:
        return self.registry.list_integrations()

    def call_external_api(
        self,
        *,
        method: str,
        path: str,
        payload: dict | list | None = None,
        params: dict | None = None,
    ) -> IntegrationResult:
        client = self.registry.get("external_api")

        data = client.request(
            method,
            path,
            params=params,
            json=payload,
        )

        return IntegrationResult(
            integration="external_api",
            success=True,
            data=data,
            message="External API request completed.",
        )

    def send_email(
        self,
        *,
        recipients: list[str],
        subject: str,
        body: str,
        cc: list[str] | None = None,
    ) -> IntegrationResult:
        client = self.registry.get("email")

        data = client.send_email(
            recipients=recipients,
            subject=subject,
            body=body,
            cc=cc,
        )

        return IntegrationResult(
            integration="email",
            success=True,
            data=data,
            message="Email sent successfully.",
        )

    def execute_database_query(
        self,
        *,
        query: str,
        parameters: dict[str, Any] | None = None,
    ) -> IntegrationResult:
        connector = self.registry.get("database")

        data = connector.execute_query(
            query=query,
            parameters=parameters,
        )

        return IntegrationResult(
            integration="database",
            success=True,
            data=data,
            message="Database query completed.",
        )

    def health_check(self) -> dict:
        results = {}

        for integration in self.registry.list_integrations():
            name = integration["name"]

            try:
                provider = self.registry.get(name)

                if name == "database":
                    healthy = provider.health_check()
                else:
                    # No external side effect or network request here.
                    healthy = True

                results[name] = {
                    "configured": True,
                    "healthy": healthy,
                }

            except Exception:
                results[name] = {
                    "configured": True,
                    "healthy": False,
                }

        return results