import json
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from app.ai.providers.base import (
    AuthenticationError,
    GenerationRequest,
    ProviderError,
    RateLimitError,
    TemporaryProviderError,
    ToolCall,
)
from app.ai.providers.groq_provider import GroqProvider


@pytest.fixture
def anyio_backend():
    return "asyncio"


def make_provider(response):
    """Create a Groq provider with a mocked SDK response."""

    provider = GroqProvider()

    raw_response = SimpleNamespace(
        headers={
            "x-ratelimit-limit-requests": "1000",
            "x-ratelimit-remaining-requests": "999",
            "x-ratelimit-reset-requests": "1m26s",
            "x-ratelimit-limit-tokens": "100000",
            "x-ratelimit-remaining-tokens": "95000",
            "x-ratelimit-reset-tokens": "30s",
        },
        parse=AsyncMock(return_value=response),
    )

    create_mock = AsyncMock(return_value=raw_response)

    provider._client = SimpleNamespace(
        chat=SimpleNamespace(
            completions=SimpleNamespace(
                with_raw_response=SimpleNamespace(
                    create=create_mock
                )
            )
        )
    )

    return provider, create_mock


def make_response(
    content="Investigation completed.",
    tool_calls=None,
    choices_present=True,
    usage_present=True,
):
    message = SimpleNamespace(
        content=content,
        tool_calls=tool_calls,
    )

    choice = SimpleNamespace(
        message=message,
        finish_reason="stop",
    )

    return SimpleNamespace(
        choices=[choice] if choices_present else [],
        usage=(
            SimpleNamespace(
                prompt_tokens=120,
                completion_tokens=80,
                total_tokens=200,
            )
            if usage_present
            else None
        ),
    )


@pytest.mark.anyio
async def test_generate_returns_text_response():
    response = make_response()

    provider, create_mock = make_provider(response)

    request = GenerationRequest(
        system_prompt="You are FaultLens.",
        user_prompt="Analyze this incident.",
        temperature=0.2,
        max_output_tokens=500,
    )

    result = await provider.generate(
        "test-model",
        request,
    )

    assert result.content == "Investigation completed."
    assert result.provider == "groq"
    assert result.model == "test-model"
    assert result.finish_reason == "stop"

    assert result.usage == {
        "prompt_tokens": 120,
        "completion_tokens": 80,
        "total_tokens": 200,
    }

    create_mock.assert_awaited_once()

    args = create_mock.await_args.kwargs

    assert args["model"] == "test-model"
    assert args["messages"] == [
        {
            "role": "system",
            "content": "You are FaultLens.",
        },
        {
            "role": "user",
            "content": "Analyze this incident.",
        },
    ]

    assert args["temperature"] == 0.2
    assert args["max_completion_tokens"] == 500


@pytest.mark.anyio
async def test_generate_preserves_conversation_messages():
    response = make_response()

    provider, create_mock = make_provider(response)

    conversation = [
        {
            "role": "user",
            "content": "Find database errors.",
        },
        {
            "role": "assistant",
            "content": "I found three errors.",
        },
        {
            "role": "tool",
            "tool_call_id": "call-1",
            "content": '{"matches": 3}',
        },
    ]

    request = GenerationRequest(
        system_prompt="You are FaultLens.",
        user_prompt="",
        messages=conversation,
    )

    await provider.generate("test-model", request)

    args = create_mock.await_args.kwargs

    assert args["messages"] == [
        {
            "role": "system",
            "content": "You are FaultLens.",
        },
        *conversation,
    ]


@pytest.mark.anyio
async def test_generate_passes_tool_definitions_and_choice():
    response = make_response()

    provider, create_mock = make_provider(response)

    tools = [
        {
            "name": "search_logs",
            "description": "Search incident logs.",
            "parameters": {
                "type": "object",
                "properties": {
                    "keyword": {
                        "type": "string",
                    }
                },
                "required": ["keyword"],
            },
        }
    ]

    request = GenerationRequest(
        system_prompt="You are FaultLens.",
        user_prompt="Search for database errors.",
        tools=tools,
        tool_choice="auto",
    )

    await provider.generate("test-model", request)

    args = create_mock.await_args.kwargs

    assert args["tools"] == [
        {
            "type": "function",
            "function": {
                "name": "search_logs",
                "description": "Search incident logs.",
                "parameters": tools[0]["parameters"],
            },
        }
    ]

    assert args["tool_choice"] == "auto"


@pytest.mark.anyio
async def test_generate_parses_tool_calls():
    raw_tool_call = SimpleNamespace(
        id="call-123",
        function=SimpleNamespace(
            name="search_logs",
            arguments=json.dumps({
                "keyword": "database timeout",
            }),
        ),
    )

    response = make_response(
        content=None,
        tool_calls=[raw_tool_call],
    )

    provider, _ = make_provider(response)

    request = GenerationRequest(
        system_prompt="You are FaultLens.",
        user_prompt="Search the logs.",
        tools=[
            {
                "name": "search_logs",
                "description": "Search logs.",
                "parameters": {
                    "type": "object",
                    "properties": {},
                },
            }
        ],
    )

    result = await provider.generate(
        "test-model",
        request,
    )

    assert result.content == ""

    assert result.tool_calls == [
        ToolCall(
            id="call-123",
            name="search_logs",
            arguments={
                "keyword": "database timeout",
            },
        )
    ]


@pytest.mark.anyio
async def test_generate_captures_rate_limit_headers():
    response = make_response()

    provider, _ = make_provider(response)

    request = GenerationRequest(
        system_prompt="You are FaultLens.",
        user_prompt="Analyze the incident.",
    )

    result = await provider.generate(
        "test-model",
        request,
    )

    assert result.rate_limits[
        "x-ratelimit-limit-requests"
    ] == "1000"

    assert result.rate_limits[
        "x-ratelimit-remaining-requests"
    ] == "999"

    assert result.rate_limits[
        "x-ratelimit-reset-requests"
    ] == "1m26s"

    assert result.rate_limits[
        "x-ratelimit-remaining-tokens"
    ] == "95000"


@pytest.mark.anyio
async def test_generate_rejects_empty_choices():
    response = make_response(
        choices_present=False,
    )

    provider, _ = make_provider(response)

    request = GenerationRequest(
        system_prompt="You are FaultLens.",
        user_prompt="Analyze the incident.",
    )

    with pytest.raises(
        ProviderError,
        match="no response choices",
    ):
        await provider.generate(
            "test-model",
            request,
        )


@pytest.mark.anyio
async def test_generate_rejects_empty_response():
    response = make_response(
        content=None,
        tool_calls=None,
    )

    provider, _ = make_provider(response)

    request = GenerationRequest(
        system_prompt="You are FaultLens.",
        user_prompt="Analyze the incident.",
    )

    with pytest.raises(
        ProviderError,
        match="empty response",
    ):
        await provider.generate(
            "test-model",
            request,
        )


@pytest.mark.anyio
async def test_generate_rejects_missing_api_client():
    provider = GroqProvider()
    provider._client = None

    request = GenerationRequest(
        system_prompt="You are FaultLens.",
        user_prompt="Analyze the incident.",
    )

    with pytest.raises(AuthenticationError):
        await provider.generate(
            "test-model",
            request,
        )
