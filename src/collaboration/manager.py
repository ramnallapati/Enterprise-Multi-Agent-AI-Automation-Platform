import time
from uuid import UUID

from src.agents.context import AgentContext
from src.agents.result import AgentExecutionStatus
from src.collaboration.blackboard import SharedBlackboard
from src.collaboration.event_tracker import CollaborationEventTracker
from src.collaboration.exceptions import (
    AgentDelegationError,
    CollaborationPermissionError,
)
from src.collaboration.message_bus import AgentMessageBus
from src.collaboration.models import (
    CollaborationEventType,
    CollaborationMessage,
    DelegationRequest,
    DelegationResult,
    MessageType,
)
from src.collaboration.permissions import CollaborationAccessController
from src.collaboration.exceptions import AgentCommunicationError


class CollaborationManager:
    """Coordinates communication and task delegation between agents."""

    def __init__(
        self,
        registry,
        message_bus: AgentMessageBus | None = None,
        blackboard: SharedBlackboard | None = None,
        access_controller: CollaborationAccessController | None = None,
        event_tracker: CollaborationEventTracker | None = None,
    ) -> None:
        self.registry = registry
        self.message_bus = message_bus or AgentMessageBus()
        self.blackboard = blackboard or SharedBlackboard()
        self.access_controller = (
            access_controller or CollaborationAccessController()
        )
        self.event_tracker = (
            event_tracker or CollaborationEventTracker()
        )

    async def send_message(
        self,
        workflow_id: UUID,
        tenant_id: UUID,
        sender_agent_id: str,
        receiver_agent_id: str,
        subject: str,
        content: str,
        message_type: MessageType = MessageType.NOTIFICATION,
    ) -> CollaborationMessage:
        self._require_registered(sender_agent_id)
        self._require_registered(receiver_agent_id)

        self.access_controller.require_access(
            sender_agent_id,
            receiver_agent_id,
        )

        message = CollaborationMessage(
            workflow_id=workflow_id,
            tenant_id=tenant_id,
            sender_agent_id=sender_agent_id,
            receiver_agent_id=receiver_agent_id,
            message_type=message_type,
            subject=subject,
            content=content,
        )

        await self.message_bus.publish(message)

        await self.event_tracker.record(
            workflow_id=workflow_id,
            tenant_id=tenant_id,
            event_type=CollaborationEventType.MESSAGE_SENT,
            agent_id=sender_agent_id,
            description="Agent sent a collaboration message.",
            metadata={
                "receiver_agent_id": receiver_agent_id,
                "message_id": str(message.message_id),
            },
        )

        return message

    async def get_inbox(
        self,
        workflow_id: UUID,
        tenant_id: UUID,
        agent_id: str,
        limit: int = 100,
    ) -> list[CollaborationMessage]:
        self._require_registered(agent_id)

        messages = await self.message_bus.get_inbox(
            workflow_id=workflow_id,
            agent_id=agent_id,
            limit=limit,
        )

        # Do not expose messages belonging to another tenant.
        return [
            message
            for message in messages
            if message.tenant_id == tenant_id
        ]

    async def delegate_task(
        self,
        request: DelegationRequest,
    ) -> DelegationResult:
        started = time.perf_counter()

        self._require_registered(request.source_agent_id)
        target_agent = self._require_registered(
            request.target_agent_id
        )

        self.access_controller.require_access(
            request.source_agent_id,
            request.target_agent_id,
        )

        handoff_message = CollaborationMessage(
            workflow_id=request.workflow_id,
            tenant_id=request.tenant_id,
            sender_agent_id=request.source_agent_id,
            receiver_agent_id=request.target_agent_id,
            message_type=MessageType.HANDOFF,
            subject="Delegated task",
            content=request.task,
        )

        await self.message_bus.publish(handoff_message)

        await self.event_tracker.record(
            workflow_id=request.workflow_id,
            tenant_id=request.tenant_id,
            event_type=CollaborationEventType.TASK_DELEGATED,
            agent_id=request.source_agent_id,
            description="Agent delegated a task.",
            metadata={
                "target_agent_id": request.target_agent_id,
                "message_id": str(handoff_message.message_id),
            },
        )

        context = AgentContext(
            tenant_id=request.tenant_id,
            user_id=request.user_id,
            metadata={
                **request.metadata,
                "workflow_id": str(request.workflow_id),
                "delegated_by": request.source_agent_id,
            },
        )

        try:
            agent_result = await target_agent.execute(
                task=request.task,
                context=context,
            )

            elapsed = (time.perf_counter() - started) * 1000

            succeeded = (
                agent_result.status == AgentExecutionStatus.SUCCESS
            )

            output = (
                agent_result.output
                if isinstance(agent_result.output, dict)
                else {"value": agent_result.output}
                if agent_result.output is not None
                else None
            )

            result = DelegationResult(
                workflow_id=request.workflow_id,
                source_agent_id=request.source_agent_id,
                target_agent_id=request.target_agent_id,
                success=succeeded,
                output=output if succeeded else None,
                error=agent_result.error if not succeeded else None,
                execution_time_ms=elapsed,
            )

        except Exception as exc:
            elapsed = (time.perf_counter() - started) * 1000

            result = DelegationResult(
                workflow_id=request.workflow_id,
                source_agent_id=request.source_agent_id,
                target_agent_id=request.target_agent_id,
                success=False,
                error="Delegated agent execution failed.",
                execution_time_ms=elapsed,
            )

            await self.event_tracker.record(
                workflow_id=request.workflow_id,
                tenant_id=request.tenant_id,
                event_type=CollaborationEventType.TASK_FAILED,
                agent_id=request.target_agent_id,
                description="Delegated agent execution raised an error.",
                metadata={"error_type": type(exc).__name__},
            )

            return result

        event_type = (
            CollaborationEventType.TASK_COMPLETED
            if result.success
            else CollaborationEventType.TASK_FAILED
        )

        await self.event_tracker.record(
            workflow_id=request.workflow_id,
            tenant_id=request.tenant_id,
            event_type=event_type,
            agent_id=request.target_agent_id,
            description=(
                "Delegated task completed."
                if result.success
                else "Delegated task returned a failure."
            ),
            metadata={
                "source_agent_id": request.source_agent_id,
                "delegation_id": str(result.delegation_id),
            },
        )

        response_content = (
            str(result.output)
            if result.success
            else result.error or "Delegated task failed."
        )

        response_message = CollaborationMessage(
            workflow_id=request.workflow_id,
            tenant_id=request.tenant_id,
            sender_agent_id=request.target_agent_id,
            receiver_agent_id=request.source_agent_id,
            message_type=MessageType.RESPONSE,
            subject="Delegation result",
            content=response_content[:10000],
            correlation_id=handoff_message.message_id,
        )

        try:
            await self.message_bus.publish(response_message)
        except Exception as exc:
            raise AgentCommunicationError(
                "Task executed, but its response could not be published."
            ) from exc

        return result

    async def get_workflow_events(
        self,
        workflow_id: UUID,
        tenant_id: UUID,
        limit: int = 100,
    ):
        return await self.event_tracker.get_events(
            workflow_id=workflow_id,
            tenant_id=tenant_id,
            limit=limit,
        )

    def _require_registered(self, agent_id: str):
        try:
            return self.registry.get(agent_id)
        except Exception as exc:
            raise AgentDelegationError(
                f"Agent '{agent_id}' is not registered."
            ) from exc