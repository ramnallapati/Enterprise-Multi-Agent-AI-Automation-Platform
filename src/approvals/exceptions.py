class ApprovalError(Exception):
    """Base exception for approval operations."""


class ApprovalNotFoundError(ApprovalError):
    """Raised when an approval request cannot be found."""


class ApprovalPermissionError(ApprovalError):
    """Raised when a user cannot perform an approval operation."""


class ApprovalStateError(ApprovalError):
    """Raised when an operation is invalid for the current state."""


class ApprovalExpiredError(ApprovalError):
    """Raised when an approval request has expired."""


class ApprovalValidationError(ApprovalError):
    """Raised when approval request data is invalid."""


class ApprovalExecutionError(ApprovalError):
    """Raised when an approved action cannot be executed."""