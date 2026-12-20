
import httpx
import pytest

from src.llm.client import LLMClient
from src.llm.exceptions import (
    LLMAuthenticationError,
    LLMConfigurationError,
    LLMRateLimitError,
    LLMResponseError,
)


def make_client(handler):
    return LLMClient(
        api_key="test-api-key",
        model="test-model",
        provider="groq",
        transport=httpx.MockTransport(handler),
    )


@pytest.mark.asyncio
async def test_successful_llm_generation():
    def handler(request):
        assert request.url.path.endswith("/chat/completions")

        return httpx.Response(
            200,
            json={
                "model": "test-model",
                "choices": [
                    {
                        "message": {
                            "content": "This is a test response."
                        }
                    }
                ],
                "usage": {
                    "prompt_tokens": 10,
                    "completion_tokens": 20,
                    "total_tokens": 30,
                },
            },
        )

    client = make_client(handler)

    result = await client.generate(
        system_prompt="You are a test agent.",
        user_prompt="Explain AI.",
    )

    assert result["content"] == "This is a test response."
    assert result["model"] == "test-model"
    assert result["usage"]["total_tokens"] == 30


@pytest.mark.asyncio
async def test_authentication_error():
    client = make_client(
        lambda request: httpx.Response(401)
    )

    with pytest.raises(LLMAuthenticationError):
        await client.generate("System", "Task")


@pytest.mark.asyncio
async def test_rate_limit_error():
    client = make_client(
        lambda request: httpx.Response(429)
    )

    with pytest.raises(LLMRateLimitError):
        await client.generate("System", "Task")


@pytest.mark.asyncio
async def test_invalid_response():
    client = make_client(
        lambda request: httpx.Response(
            200,
            json={"unexpected": "response"},
        )
    )

    with pytest.raises(LLMResponseError):
        await client.generate("System", "Task")


def test_missing_api_key():
    with pytest.raises(LLMConfigurationError):
        LLMClient(
            api_key="",
            model="test-model",
        )


def test_unsupported_provider():
    with pytest.raises(LLMConfigurationError):
        LLMClient(
            api_key="test-key",
            model="test-model",
            provider="unknown-provider",
        )


@pytest.mark.asyncio
async def test_empty_prompt_is_rejected():
    client = LLMClient(
        api_key="test-key",
        model="test-model",
    )

    with pytest.raises(LLMConfigurationError):
        await client.generate(
            system_prompt="",
            user_prompt="Explain AI",
        )
