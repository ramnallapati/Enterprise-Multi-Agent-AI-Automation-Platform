"""Custom exceptions for the agent framework."""


class AgentError(Exception):
    """Base exception for agent framework errors."""


class AgentNotFoundError(AgentError):
    """Raised when an agent cannot be found."""


class AgentAlreadyRegisteredError(AgentError):
    """Raised when an agent is registered more than once."""


class AgentInactiveError(AgentError):
    """Raised when an inactive agent is executed."""


class AgentExecutionError(AgentError):
    """Raised when agent execution fails."""


class ToolPermissionError(AgentError):
    """Raised when an agent attempts to use an unauthorized tool."""


class InvalidAgentConfigurationError(AgentError):
    """Raised when agent configuration is invalid."""