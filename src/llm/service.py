
import json
from functools import lru_cache

from src.core.config import get_settings
from src.llm.client import LLMClient
from src.llm.exceptions import LLMResponseError
from src.llm.prompts import build_prompts
from src.tools.runtime import get_tool_runtime


class LLMService:
    """LLM service with controlled tool execution."""

    def __init__(
        self,
        client: LLMClient | None = None,
        max_tool_rounds: int = 5,
    ):
        if not 0 <= max_tool_rounds <= 10:
            raise ValueError(
                "max_tool_rounds must be between 0 and 10."
            )

        self.client = client or self._create_client()
        self.max_tool_rounds = max_tool_rounds

    @staticmethod
    def _create_client() -> LLMClient:
        settings = get_settings()

        return LLMClient(
            api_key=settings.llm_api_key,
            model=settings.llm_model,
            provider=settings.llm_provider,
            base_url=getattr(settings, "llm_base_url", None),
            timeout_seconds=getattr(
                settings, "llm_timeout_seconds", 60.0
            ),
            temperature=getattr(
                settings, "llm_temperature", 0.3
            ),
            max_tokens=getattr(
                settings, "llm_max_tokens", 2000
            ),
        )

    async def generate_for_agent(
        self,
        agent_type,
        task: str,
        context_metadata: dict[str, str] | None = None,
        agent_id: str | None = None,
        tenant_id: str = "system",
        user_id: str = "system",
    ) -> dict:
        system_prompt, user_prompt = build_prompts(
            agent_type=agent_type,
            task=task,
            context_metadata=context_metadata,
        )

        runtime = get_tool_runtime()

        # Agents without an explicit ID receive no tool access.
        allowed_tool_ids = (
            runtime["permissions"].get_assigned_tools(agent_id)
            if agent_id
            else set()
        )

        available_tools = [
            tool
            for tool in runtime["registry"].list_tools()
            if tool.tool_id in allowed_tool_ids
        ]

        if not available_tools or self.max_tool_rounds == 0:
            result = await self.client.generate(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
            )

            result["tool_calls"] = 0
            return result

        tool_schemas = [
            tool.to_openai_schema()
            for tool in available_tools
        ]

        messages = [
            {
                "role": "system",
                "content": system_prompt,
            },
            {
                "role": "user",
                "content": user_prompt,
            },
        ]

        total_usage = {
            "prompt_tokens": 0,
            "completion_tokens": 0,
            "total_tokens": 0,
        }

        executed_tool_calls = 0

        for _ in range(self.max_tool_rounds):
            response = await self.client.generate_with_tools(
                messages=messages,
                tools=tool_schemas,
            )

            for key in total_usage:
                total_usage[key] += response["usage"].get(key, 0)

            assistant_message = response["message"]
            tool_calls = assistant_message.get("tool_calls") or []

            if not tool_calls:
                content = assistant_message.get("content")

                if not isinstance(content, str) or not content.strip():
                    raise LLMResponseError(
                        "LLM returned no final answer."
                    )

                return {
                    "content": content.strip(),
                    "model": response["model"],
                    "provider": response["provider"],
                    "usage": total_usage,
                    "tool_calls": executed_tool_calls,
                }

            # Keep the assistant's function-call message in history.
            messages.append(assistant_message)

            for tool_call in tool_calls:
                call_id = tool_call["id"]
                function = tool_call["function"]
                tool_id = function["name"]

                try:
                    arguments = json.loads(function["arguments"])

                    if not isinstance(arguments, dict):
                        raise ValueError(
                            "Tool arguments must be a JSON object."
                        )

                    execution = await runtime["executor"].execute(
                        tool_id=tool_id,
                        arguments=arguments,
                        agent_id=agent_id or "",
                        tenant_id=tenant_id,
                        user_id=user_id,
                    )

                    tool_result = execution.model_dump(mode="json")

                except (json.JSONDecodeError, ValueError):
                    tool_result = {
                        "tool_id": tool_id,
                        "status": "failed",
                        "error": "Invalid tool arguments.",
                    }

                executed_tool_calls += 1

                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": call_id,
                        "content": json.dumps(
                            tool_result,
                            default=str,
                        ),
                    }
                )

        # One final request without tools forces a final response.
        final_messages = [
            *messages,
            {
                "role": "system",
                "content": (
                    "Provide your final answer using the tool results "
                    "already received. Do not request additional tools."
                ),
            },
        ]

        final_result = await self.client.generate(
            system_prompt=system_prompt,
            user_prompt=(
                "Conversation and tool results:\n"
                + json.dumps(final_messages, default=str)
            ),
        )

        for key in total_usage:
            total_usage[key] += final_result["usage"].get(key, 0)

        final_result["usage"] = total_usage
        final_result["tool_calls"] = executed_tool_calls

        return final_result


@lru_cache(maxsize=1)
def get_llm_service() -> LLMService:
    return LLMService()
