"""Exceptions used by the enterprise integration layer."""


class IntegrationError(Exception):
    """Base exception for integration failures."""


class IntegrationNotConfiguredError(IntegrationError):
    """Raised when an integration is not configured."""


class IntegrationConnectionError(IntegrationError):
    """Raised when an external service cannot be reached."""


class IntegrationAuthenticationError(IntegrationError):
    """Raised when external authentication fails."""


class IntegrationRequestError(IntegrationError):
    """Raised when an external request fails."""


class UnsafeQueryError(IntegrationError):
    """Raised when a database query is not read-only."""


class EmailDeliveryError(IntegrationError):
    """Raised when email delivery fails."""