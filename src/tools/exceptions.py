
class ToolError(Exception):
    """Base exception for tool operations."""


class ToolNotFoundError(ToolError):
    """Raised when a tool does not exist."""


class ToolAlreadyRegisteredError(ToolError):
    """Raised when a duplicate tool is registered."""


class ToolPermissionDeniedError(ToolError):
    """Raised when an agent cannot access a tool."""


class ToolExecutionError(ToolError):
    """Raised when tool execution fails."""


class ToolInputValidationError(ToolError):
    """Raised when tool input is invalid."""
