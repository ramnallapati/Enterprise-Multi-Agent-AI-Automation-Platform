"""Reusable abstract base class for all AI agents."""

from abc import ABC, abstractmethod
from datetime import datetime, timezone
from time import perf_counter
from typing import Any

from src.agents.context import AgentContext
from src.agents.exceptions import (
    AgentExecutionError,
    AgentInactiveError,
)
from src.agents.metadata import AgentMetadata, AgentStatus
from src.agents.result import AgentExecutionStatus, AgentResult


class BaseAgent(ABC):
    """Abstract base class for specialized agents."""

    def __init__(self, metadata: AgentMetadata):
        self.metadata = metadata

    @property
    def agent_id(self) -> str:
        return self.metadata.agent_id

    @property
    def is_active(self) -> bool:
        return self.metadata.status == AgentStatus.ACTIVE

    def activate(self) -> None:
        """Activate the agent."""
        self.metadata.status = AgentStatus.ACTIVE

    def deactivate(self) -> None:
        """Deactivate the agent."""
        self.metadata.status = AgentStatus.INACTIVE

    @abstractmethod
    async def process(
        self,
        task: str,
        context: AgentContext,
    ) -> dict[str, Any]:
        """Implement the specialized agent's task processing."""

    async def execute(
        self,
        task: str,
        context: AgentContext,
    ) -> AgentResult:
        """Execute a task and normalize the returned result."""

        if not self.is_active:
            raise AgentInactiveError(
                f"Agent '{self.agent_id}' is not active."
            )

        if not task or not task.strip():
            raise ValueError("Agent task cannot be empty.")

        started_at = datetime.now(timezone.utc)
        start_time = perf_counter()

        try:
            output = await self.process(
                task=task.strip(),
                context=context,
            )

            if not isinstance(output, dict):
                raise TypeError(
                    "Agent process() must return a dictionary."
                )

            elapsed = (perf_counter() - start_time) * 1000

            return AgentResult(
                execution_id=context.execution_id,
                agent_id=self.agent_id,
                status=AgentExecutionStatus.SUCCESS,
                output=output,
                execution_time_ms=round(elapsed, 3),
                started_at=started_at,
            )

        except Exception as exc:
            elapsed = (perf_counter() - start_time) * 1000

            raise AgentExecutionError(
                f"Execution failed for agent '{self.agent_id}': {exc}"
            ) from exc