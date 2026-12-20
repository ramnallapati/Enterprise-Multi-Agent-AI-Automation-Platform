"""Enterprise integration package."""

from src.integrations.database_connector import DatabaseConnector
from src.integrations.email_client import EmailClient
from src.integrations.exceptions import (
    EmailDeliveryError,
    IntegrationAuthenticationError,
    IntegrationConnectionError,
    IntegrationError,
    IntegrationNotConfiguredError,
    IntegrationRequestError,
    UnsafeQueryError,
)
from src.integrations.http_client import ExternalAPIClient
from src.integrations.models import (
    IntegrationMetadata,
    IntegrationResult,
)
from src.integrations.registry import IntegrationRegistry
from src.integrations.service import IntegrationService

__all__ = [
    "DatabaseConnector",
    "EmailClient",
    "EmailDeliveryError",
    "ExternalAPIClient",
    "IntegrationAuthenticationError",
    "IntegrationConnectionError",
    "IntegrationError",
    "IntegrationMetadata",
    "IntegrationNotConfiguredError",
    "IntegrationRegistry",
    "IntegrationRequestError",
    "IntegrationResult",
    "IntegrationService",
    "UnsafeQueryError",
]