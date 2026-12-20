
from typing import Any

import httpx

from src.llm.exceptions import (
    LLMAuthenticationError,
    LLMConfigurationError,
    LLMProviderError,
    LLMRateLimitError,
    LLMResponseError,
)


DEFAULT_BASE_URLS = {
    "groq": "https://api.groq.com/openai/v1",
    "openai": "https://api.openai.com/v1",
}


class LLMClient:
    """Asynchronous client for OpenAI-compatible chat APIs."""

    def __init__(
        self,
        api_key: str,
        model: str,
        provider: str = "groq",
        base_url: str | None = None,
        timeout_seconds: float = 60.0,
        temperature: float = 0.3,
        max_tokens: int = 2000,
        transport: httpx.AsyncBaseTransport | None = None,
    ):
        if not api_key or not api_key.strip():
            raise LLMConfigurationError(
                "LLM_API_KEY is not configured."
            )

        if not model or not model.strip():
            raise LLMConfigurationError(
                "LLM_MODEL is not configured."
            )

        normalized_provider = provider.strip().lower()

        resolved_base_url = (
            base_url
            or DEFAULT_BASE_URLS.get(normalized_provider)
        )

        if not resolved_base_url:
            raise LLMConfigurationError(
                f"Unsupported LLM provider: {provider}"
            )

        if timeout_seconds <= 0:
            raise LLMConfigurationError(
                "LLM timeout must be positive."
            )

        if not 0 <= temperature <= 2:
            raise LLMConfigurationError(
                "LLM temperature must be between 0 and 2."
            )

        if max_tokens <= 0:
            raise LLMConfigurationError(
                "LLM max_tokens must be positive."
            )

        self.api_key = api_key
        self.model = model
        self.provider = normalized_provider
        self.base_url = resolved_base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.transport = transport

    async def generate(
        self,
        system_prompt: str,
        user_prompt: str,
    ) -> dict[str, Any]:
        """Generate a response using the configured provider."""

        if not system_prompt.strip() or not user_prompt.strip():
            raise LLMConfigurationError(
                "System prompt and user prompt are required."
            )

        url = f"{self.base_url}/chat/completions"

        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "system",
                    "content": system_prompt,
                },
                {
                    "role": "user",
                    "content": user_prompt,
                },
            ],
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
        }

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        try:
            async with httpx.AsyncClient(
                timeout=self.timeout_seconds,
                transport=self.transport,
            ) as client:
                response = await client.post(
                    url,
                    headers=headers,
                    json=payload,
                )

            if response.status_code == 401:
                raise LLMAuthenticationError(
                    "LLM provider authentication failed."
                )

            if response.status_code == 429:
                raise LLMRateLimitError(
                    "LLM provider rate limit reached."
                )

            if response.status_code >= 400:
                raise LLMProviderError(
                    f"LLM provider returned HTTP "
                    f"{response.status_code}."
                )

            try:
                data = response.json()
                content = data["choices"][0]["message"]["content"]
            except (ValueError, KeyError, IndexError, TypeError) as exc:
                raise LLMResponseError(
                    "Invalid response received from LLM provider."
                ) from exc

            if not isinstance(content, str) or not content.strip():
                raise LLMResponseError(
                    "LLM provider returned an empty response."
                )

            usage = data.get("usage") or {}

            return {
                "content": content.strip(),
                "model": data.get("model", self.model),
                "provider": self.provider,
                "usage": {
                    "prompt_tokens": usage.get("prompt_tokens", 0),
                    "completion_tokens": usage.get(
                        "completion_tokens", 0
                    ),
                    "total_tokens": usage.get("total_tokens", 0),
                },
            }

        except httpx.TimeoutException as exc:
            raise LLMProviderError(
                "LLM provider request timed out."
            ) from exc

        except httpx.RequestError as exc:
            raise LLMProviderError(
                "Unable to connect to the LLM provider."
            ) from exc
            
    
    async def generate_with_tools(
        self,
        messages: list[dict],
        tools: list[dict],
    ) -> dict:
        """Request an LLM response with function/tool calling."""

        if not messages:
            raise LLMConfigurationError(
                "At least one message is required."
            )

        if not tools:
            raise LLMConfigurationError(
                "At least one tool schema is required."
            )

        url = f"{self.base_url}/chat/completions"

        payload = {
            "model": self.model,
            "messages": messages,
            "tools": tools,
            "tool_choice": "auto",
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
        }

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        try:
            async with httpx.AsyncClient(
                timeout=self.timeout_seconds,
                transport=self.transport,
            ) as client:
                response = await client.post(
                    url,
                    headers=headers,
                    json=payload,
                )

            if response.status_code == 401:
                raise LLMAuthenticationError(
                    "LLM provider authentication failed."
                )

            if response.status_code == 429:
                raise LLMRateLimitError(
                    "LLM provider rate limit reached."
                )

            if response.status_code >= 400:
                raise LLMProviderError(
                    f"LLM provider returned HTTP "
                    f"{response.status_code}."
                )

            try:
                data = response.json()
                message = data["choices"][0]["message"]
            except (ValueError, KeyError, IndexError, TypeError) as exc:
                raise LLMResponseError(
                    "Invalid tool-calling response from provider."
                ) from exc

            if not isinstance(message, dict):
                raise LLMResponseError(
                    "Invalid assistant message."
                )

            tool_calls = message.get("tool_calls") or []

            if not isinstance(tool_calls, list):
                raise LLMResponseError(
                    "Invalid tool-call structure."
                )

            for tool_call in tool_calls:
                if not isinstance(tool_call, dict):
                    raise LLMResponseError(
                        "Invalid tool-call entry."
                    )

                function = tool_call.get("function")

                if not isinstance(function, dict):
                    raise LLMResponseError(
                        "Invalid function-call entry."
                    )

                if not isinstance(function.get("name"), str):
                    raise LLMResponseError(
                        "Missing function name."
                    )

                if not isinstance(function.get("arguments"), str):
                    raise LLMResponseError(
                        "Invalid function arguments."
                    )

            usage = data.get("usage") or {}

            return {
                "message": message,
                "model": data.get("model", self.model),
                "provider": self.provider,
                "usage": {
                    "prompt_tokens": usage.get("prompt_tokens", 0),
                    "completion_tokens": usage.get(
                        "completion_tokens", 0
                    ),
                    "total_tokens": usage.get("total_tokens", 0),
                },
            }

        except httpx.TimeoutException as exc:
            raise LLMProviderError(
                "LLM provider request timed out."
            ) from exc

        except httpx.RequestError as exc:
            raise LLMProviderError(
                "Unable to connect to the LLM provider."
            ) from exc

