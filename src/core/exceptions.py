
"""Application-wide exception definitions."""


class ApplicationError(Exception):
    """Base exception for application-level failures."""

    def __init__(
        self,
        message: str,
        error_code: str = "APPLICATION_ERROR",
        status_code: int = 500,
    ) -> None:
        self.message = message
        self.error_code = error_code
        self.status_code = status_code

        super().__init__(message)


class ConfigurationError(ApplicationError):
    """Raised when application configuration is invalid."""

    def __init__(self, message: str) -> None:
        super().__init__(
            message=message,
            error_code="CONFIGURATION_ERROR",
            status_code=500,
        )


class ResourceNotFoundError(ApplicationError):
    """Raised when a requested resource does not exist."""

    def __init__(self, message: str) -> None:
        super().__init__(
            message=message,
            error_code="RESOURCE_NOT_FOUND",
            status_code=404,
        )


class PermissionDeniedError(ApplicationError):
    """Raised when an operation is not authorized."""

    def __init__(self, message: str) -> None:
        super().__init__(
            message=message,
            error_code="PERMISSION_DENIED",
            status_code=403,
        )


class ExternalServiceError(ApplicationError):
    """Raised when an external integration fails."""

    def __init__(self, message: str) -> None:
        super().__init__(
            message=message,
            error_code="EXTERNAL_SERVICE_ERROR",
            status_code=502,
        )
