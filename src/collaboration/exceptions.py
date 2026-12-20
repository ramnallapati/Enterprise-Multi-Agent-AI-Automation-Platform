class CollaborationError(Exception):
    """Base exception for collaboration operations."""


class InvalidCollaborationMessageError(CollaborationError):
    """Raised when a collaboration message is invalid."""


class AgentCommunicationError(CollaborationError):
    """Raised when agent communication fails."""


class AgentDelegationError(CollaborationError):
    """Raised when an agent delegation fails."""


class CollaborationPermissionError(CollaborationError):
    """Raised when an agent is not authorized to collaborate."""


class BlackboardError(CollaborationError):
    """Raised when a shared blackboard operation fails."""