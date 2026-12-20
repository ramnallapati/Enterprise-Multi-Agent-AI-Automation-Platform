
import asyncio
import json
import time

from pydantic import ValidationError

from src.tools.audit import ToolAuditLogger
from src.tools.exceptions import (
    ToolError,
    ToolInputValidationError,
    ToolNotFoundError,
    ToolPermissionDeniedError,
)
from src.tools.permissions import ToolAccessController
from src.tools.registry import ToolRegistry
from src.tools.schemas import (
    ToolAuditRecord,
    ToolExecutionResult,
    ToolStatus,
)


class ToolExecutor:
    """Secure execution gateway for registered tools."""

    def __init__(
        self,
        registry: ToolRegistry,
        permissions: ToolAccessController,
        audit_logger: ToolAuditLogger,
        max_output_chars: int = 20000,
    ):
        if max_output_chars <= 0:
            raise ValueError("max_output_chars must be positive.")

        self.registry = registry
        self.permissions = permissions
        self.audit_logger = audit_logger
        self.max_output_chars = max_output_chars

    async def execute(
        self,
        tool_id: str,
        arguments: dict,
        agent_id: str,
        tenant_id: str,
        user_id: str,
    ) -> ToolExecutionResult:
        started = time.perf_counter()

        try:
            # 1. Retrieve registered tool.
            tool = self.registry.get(tool_id)

            # 2. Verify agent authorization.
            self.permissions.require_access(
                agent_id=agent_id,
                tool_id=tool_id,
            )

            # 3. Validate input type.
            if not isinstance(arguments, dict):
                raise ToolInputValidationError(
                    "Tool arguments must be a JSON object."
                )

            # 4. Validate against the tool's Pydantic schema.
            try:
                validated_arguments = tool.validate_arguments(
                    arguments
                )
            except ValidationError as exc:
                raise ToolInputValidationError(
                    "Tool arguments failed validation."
                ) from exc

            # 5. Execute with timeout protection.
            result = await asyncio.wait_for(
                tool.execute(validated_arguments),
                timeout=tool.timeout_seconds,
            )

            # 6. Validate tool output.
            if not isinstance(result, dict):
                raise ToolError(
                    "Tool returned an invalid result."
                )

            serialized = json.dumps(result, default=str)

            if len(serialized) > self.max_output_chars:
                raise ToolError(
                    "Tool output exceeded the allowed size."
                )

            execution_result = ToolExecutionResult(
                tool_id=tool_id,
                status=ToolStatus.SUCCESS,
                result=result,
                execution_time_ms=(
                    time.perf_counter() - started
                ) * 1000,
            )

        except asyncio.TimeoutError:
            execution_result = ToolExecutionResult(
                tool_id=tool_id,
                status=ToolStatus.FAILED,
                error="Tool execution timed out.",
                execution_time_ms=(
                    time.perf_counter() - started
                ) * 1000,
            )

        except ToolNotFoundError:
            execution_result = ToolExecutionResult(
                tool_id=tool_id,
                status=ToolStatus.FAILED,
                error="Requested tool is unavailable.",
                execution_time_ms=(
                    time.perf_counter() - started
                ) * 1000,
            )

        except ToolPermissionDeniedError:
            execution_result = ToolExecutionResult(
                tool_id=tool_id,
                status=ToolStatus.DENIED,
                error="Agent is not authorized to execute this tool.",
                execution_time_ms=(
                    time.perf_counter() - started
                ) * 1000,
            )

        except Exception as exc:
            execution_result = ToolExecutionResult(
                tool_id=tool_id,
                status=ToolStatus.FAILED,
                error=(
                    str(exc)
                    if isinstance(exc, ToolError)
                    else "Tool execution failed."
                ),
                execution_time_ms=(
                    time.perf_counter() - started
                ) * 1000,
            )

        # 7. Record every execution attempt.
        self.audit_logger.record(
            ToolAuditRecord(
                tool_id=tool_id,
                agent_id=agent_id,
                tenant_id=tenant_id,
                user_id=user_id,
                status=execution_result.status,
                execution_time_ms=execution_result.execution_time_ms,
            )
        )

        return execution_result
