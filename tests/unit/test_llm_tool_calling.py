
import json
from unittest.mock import AsyncMock, patch

import pytest

from src.agents.metadata import AgentType
from src.llm.service import LLMService
from src.tools.audit import ToolAuditLogger
from src.tools.builtin.calculator import SafeCalculatorTool
from src.tools.executor import ToolExecutor
from src.tools.permissions import ToolAccessController
from src.tools.registry import ToolRegistry


@pytest.mark.asyncio
async def test_llm_calls_calculator_tool():
    service = LLMService(
        client=AsyncMock(),
        max_tool_rounds=3,
    )

    tool_call_response = {
        "message": {
            "role": "assistant",
            "content": None,
            "tool_calls": [
                {
                    "id": "call_123",
                    "type": "function",
                    "function": {
                        "name": "calculator",
                        "arguments": json.dumps(
                            {"expression": "10 + 20"}
                        ),
                    },
                }
            ],
        },
        "model": "test-model",
        "provider": "groq",
        "usage": {
            "prompt_tokens": 10,
            "completion_tokens": 10,
            "total_tokens": 20,
        },
    }

    final_tool_response = {
        "message": {
            "role": "assistant",
            "content": "The result is 30.",
            "tool_calls": [],
        },
        "model": "test-model",
        "provider": "groq",
        "usage": {
            "prompt_tokens": 20,
            "completion_tokens": 10,
            "total_tokens": 30,
        },
    }

    # First response requests a tool.
    # Second response returns the final answer.
    service.client.generate_with_tools = AsyncMock(
        side_effect=[
            tool_call_response,
            final_tool_response,
        ]
    )

    service.client.generate = AsyncMock()

    with patch(
        "src.llm.service.get_tool_runtime"
    ) as runtime_mock:

        registry = ToolRegistry()
        registry.register(SafeCalculatorTool())

        permissions = ToolAccessController()
        permissions.assign("coding_agent", "calculator")

        executor = ToolExecutor(
            registry=registry,
            permissions=permissions,
            audit_logger=ToolAuditLogger(),
        )

        runtime_mock.return_value = {
            "registry": registry,
            "permissions": permissions,
            "executor": executor,
        }

        result = await service.generate_for_agent(
            agent_type=AgentType.CODING,
            task="Calculate 10 + 20",
            agent_id="coding_agent",
            tenant_id="tenant-1",
            user_id="user-1",
        )

    assert result["content"] == "The result is 30."
    assert result["tool_calls"] == 1

    # One tool request and one final LLM response.
    assert (
        service.client.generate_with_tools.await_count == 2
    )

    # Normal generation is not used in this flow.
    service.client.generate.assert_not_awaited()


@pytest.mark.asyncio
async def test_agent_without_permissions_uses_normal_generation():
    service = LLMService(client=AsyncMock())

    service.client.generate = AsyncMock(
        return_value={
            "content": "Normal answer",
            "model": "test-model",
            "provider": "groq",
            "usage": {
                "prompt_tokens": 1,
                "completion_tokens": 1,
                "total_tokens": 2,
            },
        }
    )

    with patch(
        "src.llm.service.get_tool_runtime"
    ) as runtime_mock:

        runtime_mock.return_value = {
            "registry": ToolRegistry(),
            "permissions": ToolAccessController(),
            "executor": None,
        }

        result = await service.generate_for_agent(
            agent_type=AgentType.RESEARCH,
            task="Explain AI",
            agent_id=None,
        )

    assert result["content"] == "Normal answer"
    assert result["tool_calls"] == 0

    service.client.generate.assert_awaited_once()
    service.client.generate_with_tools.assert_not_awaited()
