class QAError(Exception):
    """Base exception for quality assurance operations."""


class QAInputValidationError(QAError):
    """Raised when QA input is invalid."""


class QAEvaluationError(QAError):
    """Raised when quality evaluation fails."""


class QAConfigurationError(QAError):
    """Raised when QA configuration is invalid."""