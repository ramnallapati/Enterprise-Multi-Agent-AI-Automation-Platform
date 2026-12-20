from datetime import datetime, timezone
from uuid import UUID

from src.approvals.exceptions import (
    ApprovalExpiredError,
    ApprovalPermissionError,
    ApprovalStateError,
)
from src.approvals.models import ApprovalRequest, ApprovalStatus


class ApprovalPolicy:
    """Defines the rules governing approval requests."""

    def __init__(
        self,
        allow_self_approval: bool = False,
        max_expiry_hours: int = 168,
    ) -> None:
        if max_expiry_hours < 1:
            raise ValueError(
                "max_expiry_hours must be greater than zero."
            )

        self.allow_self_approval = allow_self_approval
        self.max_expiry_hours = max_expiry_hours

    def validate_creation(
        self,
        request: ApprovalRequest,
    ) -> None:
        if not request.authorized_approver_ids:
            raise ApprovalPermissionError(
                "At least one authorized approver is required."
            )

        if (
            not self.allow_self_approval
            and request.requested_by in request.authorized_approver_ids
        ):
            raise ApprovalPermissionError(
                "The requester cannot be an authorized approver."
            )

        maximum_expiry = (
            request.requested_at.timestamp()
            + self.max_expiry_hours * 3600
        )

        if request.expires_at.timestamp() > maximum_expiry:
            raise ApprovalStateError(
                "Approval expiry exceeds the configured maximum."
            )

    def validate_approver(
        self,
        request: ApprovalRequest,
        approver_id: UUID,
    ) -> None:
        if approver_id not in request.authorized_approver_ids:
            raise ApprovalPermissionError(
                "User is not an authorized approver."
            )

        if (
            not self.allow_self_approval
            and approver_id == request.requested_by
        ):
            raise ApprovalPermissionError(
                "Self-approval is not permitted."
            )

    @staticmethod
    def ensure_pending(request: ApprovalRequest) -> None:
        if request.status != ApprovalStatus.PENDING:
            raise ApprovalStateError(
                f"Approval request is {request.status.value}, "
                "not pending."
            )

    @staticmethod
    def ensure_not_expired(request: ApprovalRequest) -> None:
        now = datetime.now(timezone.utc)

        if request.expires_at <= now:
            raise ApprovalExpiredError(
                "Approval request has expired."
            )