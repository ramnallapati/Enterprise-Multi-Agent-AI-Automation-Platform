
class OrchestrationError(Exception):
    """Base exception for orchestration errors."""


class WorkflowValidationError(OrchestrationError):
    """Raised when a workflow definition is invalid."""


class AgentSelectionError(OrchestrationError):
    """Raised when a suitable agent cannot be selected."""


class WorkflowExecutionError(OrchestrationError):
    """Raised when workflow execution fails."""


class WorkflowDependencyError(OrchestrationError):
    """Raised when a workflow dependency is invalid."""


class StepExecutionError(OrchestrationError):
    """Raised when a workflow step fails."""
