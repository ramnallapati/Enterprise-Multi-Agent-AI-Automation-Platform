
class LLMError(Exception):
    """Base exception for LLM operations."""


class LLMConfigurationError(LLMError):
    """Raised when LLM configuration is invalid."""


class LLMAuthenticationError(LLMError):
    """Raised when provider authentication fails."""


class LLMRateLimitError(LLMError):
    """Raised when the provider rate limit is reached."""


class LLMProviderError(LLMError):
    """Raised when the LLM provider returns an error."""


class LLMResponseError(LLMError):
    """Raised when the provider response is invalid."""

