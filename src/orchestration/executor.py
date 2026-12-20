
import asyncio
import json
import time

from src.agents.context import AgentContext
from src.orchestration.models import (
    StepExecutionRecord,
    StepStatus,
)


class StepExecutor:
    """Executes an individual workflow step."""

    def __init__(self, agent_selector):
        self.agent_selector = agent_selector

    async def execute(
        self,
        step,
        registry,
        tenant_id: str,
        user_id: str,
        dependency_outputs: dict[str, str],
        workflow_id: str,
    ) -> StepExecutionRecord:
        started = time.perf_counter()
        attempts = 0
        last_error = None

        try:
            agent = self.agent_selector.select(
                task=step.task,
                registry=registry,
                agent_id=step.agent_id,
            )

            while attempts <= step.max_retries:
                attempts += 1

                context = AgentContext(
                    tenant_id=tenant_id,
                    user_id=user_id,
                    metadata={
                        "workflow_id": workflow_id,
                        "step_id": step.step_id,
                        "previous_outputs": json.dumps(
                            dependency_outputs
                        ),
                    },
                )

                try:
                    result = await asyncio.wait_for(
                        agent.execute(
                            task=step.task,
                            context=context,
                        ),
                        timeout=step.timeout_seconds,
                    )

                    output = result.output

                    return StepExecutionRecord(
                        step_id=step.step_id,
                        task=step.task,
                        agent_id=agent.agent_id,
                        status=StepStatus.COMPLETED,
                        output=(
                            output
                            if isinstance(output, str)
                            else json.dumps(output, default=str)
                        ),
                        attempts=attempts,
                        execution_time_ms=(
                            time.perf_counter() - started
                        ) * 1000,
                    )

                except asyncio.TimeoutError:
                    last_error = (
                        f"Agent execution timed out after "
                        f"{step.timeout_seconds} seconds."
                    )

                except Exception as exc:
                    last_error = str(exc)

            return StepExecutionRecord(
                step_id=step.step_id,
                task=step.task,
                agent_id=agent.agent_id,
                status=StepStatus.FAILED,
                error=last_error or "Execution failed.",
                attempts=attempts,
                execution_time_ms=(
                    time.perf_counter() - started
                ) * 1000,
            )

        except Exception as exc:
            return StepExecutionRecord(
                step_id=step.step_id,
                task=step.task,
                status=StepStatus.FAILED,
                error=str(exc),
                attempts=attempts,
                execution_time_ms=(
                    time.perf_counter() - started
                ) * 1000,
            )
