import json
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from app.ai.providers.base import (
    AuthenticationError,
    GenerationRequest,
    ProviderError,
)
from app.ai.providers.gemini_provider import GeminiProvider


@pytest.fixture
def provider():
    instance = GeminiProvider()
    instance._client = SimpleNamespace(
        aio=SimpleNamespace(
            interactions=SimpleNamespace(
                create=AsyncMock()
            )
        )
    )
    return instance


def make_step(step_type, **kwargs):
    return {
        "type": step_type,
        **kwargs,
    }


def make_response(output_text="", steps=None, usage=None):
    return SimpleNamespace(
        output_text=output_text,
        steps=steps or [],
        usage=usage,
    )


@pytest.mark.anyio
async def test_gemini_requires_configuration():
    provider = GeminiProvider()
    provider._client = None

    with pytest.raises(AuthenticationError):
        await provider.list_models()


def test_convert_tools_to_gemini_format(provider):
    tools = [
        {
            "type": "function",
            "function": {
                "name": "search_logs",
                "description": "Search application logs.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string"}
                    },
                    "required": ["query"],
                },
            },
        }
    ]

    result = provider._convert_tools(tools)

    assert result == [
        {
            "type": "function",
            "name": "search_logs",
            "description": "Search application logs.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string"}
                },
                "required": ["query"],
            },
        }
    ]


def test_convert_empty_tools_returns_none(provider):
    assert provider._convert_tools(None) is None
    assert provider._convert_tools([]) is None


def test_extract_gemini_function_call(provider):
    steps = [
        make_step(
            "function_call",
            id="call-123",
            name="search_logs",
            arguments={"query": "database timeout"},
        )
    ]

    result = provider._extract_tool_calls(steps)

    assert len(result) == 1
    assert result[0].id == "call-123"
    assert result[0].name == "search_logs"
    assert result[0].arguments == {
        "query": "database timeout"
    }


def test_build_portable_history_uses_gemini_step_types(provider):
    messages = [
        {
            "role": "user",
            "content": "Investigate the incident.",
        }
    ]

    result = provider._build_portable_history(messages)

    assert result == [
        {
            "type": "user_input",
            "content": [
                {
                    "type": "text",
                    "text": "Investigate the incident.",
                }
            ],
        }
    ]


def test_prepare_input_preserves_native_history_and_appends_result(
    provider,
):
    original_history = [
        {
            "type": "user_input",
            "content": [
                {
                    "type": "text",
                    "text": "Find the database error.",
                }
            ],
        },
        {
            "type": "thought",
            "summary": "I should inspect the logs.",
        },
        {
            "type": "function_call",
            "id": "call-123",
            "name": "search_logs",
            "arguments": {"query": "database"},
        },
    ]

    context = {
        "provider": "gemini",
        "history": original_history,
        "processed_message_count": 1,
        "tool_names_by_id": {
            "call-123": "search_logs"
        },
    }

    messages = [
        {
            "role": "user",
            "content": "Find the database error.",
        },
        {
            "role": "assistant",
            "content": None,
            "tool_calls": [
                {
                    "id": "call-123",
                    "type": "function",
                    "function": {
                        "name": "search_logs",
                        "arguments": '{"query": "database"}',
                    },
                }
            ],
        },
        {
            "role": "tool",
            "tool_call_id": "call-123",
            "content": json.dumps(
                {
                    "success": True,
                    "result": "Database connection timeout",
                    "error": None,
                }
            ),
        },
    ]

    request = GenerationRequest(
        system_prompt="You are an incident investigator.",
        user_prompt="Find the database error.",
        messages=messages,
        provider_context=context,
    )

    history, updated_context = provider._prepare_input(request)

    # Original model-generated steps must remain unchanged.
    assert history[:3] == original_history

    # The new function result is appended exactly once.
    assert len(history) == 4

    result_step = history[3]

    assert result_step["type"] == "function_result"
    assert result_step["name"] == "search_logs"
    assert result_step["call_id"] == "call-123"
    assert result_step["result"][0]["type"] == "text"

    assert updated_context["processed_message_count"] == 3


def test_prepare_input_does_not_duplicate_function_result(provider):
    history = [
        {
            "type": "user_input",
            "content": [
                {
                    "type": "text",
                    "text": "Search logs.",
                }
            ],
        },
        {
            "type": "function_call",
            "id": "call-1",
            "name": "search_logs",
            "arguments": {},
        },
        {
            "type": "function_result",
            "name": "search_logs",
            "call_id": "call-1",
            "result": [
                {
                    "type": "text",
                    "text": "Found one error.",
                }
            ],
        },
    ]

    messages = [
        {"role": "user", "content": "Search logs."},
        {
            "role": "assistant",
            "content": None,
            "tool_calls": [
                {
                    "id": "call-1",
                    "type": "function",
                    "function": {
                        "name": "search_logs",
                        "arguments": "{}",
                    },
                }
            ],
        },
        {
            "role": "tool",
            "tool_call_id": "call-1",
            "content": "Found one error.",
        },
    ]

    request = GenerationRequest(
        system_prompt="Investigate.",
        user_prompt="Search logs.",
        messages=messages,
        provider_context={
            "provider": "gemini",
            "history": history,
            "processed_message_count": 3,
            "tool_names_by_id": {
                "call-1": "search_logs"
            },
        },
    )

    updated_history, _ = provider._prepare_input(request)

    assert len(updated_history) == 3
    assert updated_history[-1]["type"] == "function_result"


@pytest.mark.anyio
async def test_generate_returns_text_response(provider):
    provider._client.aio.interactions.create.return_value = (
        make_response(
            output_text="The database is responding normally.",
            steps=[
                make_step(
                    "model_output",
                    content=[
                        {
                            "type": "text",
                            "text": "The database is responding normally.",
                        }
                    ],
                )
            ],
            usage=SimpleNamespace(
                total_input_tokens=100,
                total_output_tokens=20,
                total_tokens=120,
            ),
        )
    )

    request = GenerationRequest(
        system_prompt="You are an investigator.",
        user_prompt="Check database status.",
    )

    result = await provider.generate("test-model", request)

    assert result.content == "The database is responding normally."
    assert result.provider == "gemini"
    assert result.model == "test-model"
    assert result.usage["prompt_tokens"] == 100
    assert result.usage["completion_tokens"] == 20
    assert result.usage["total_tokens"] == 120

    call_args = (
        provider._client.aio.interactions.create.call_args.kwargs
    )

    assert call_args["store"] is False
    assert call_args["input"][0]["type"] == "user_input"


@pytest.mark.anyio
async def test_generate_returns_tool_calls_and_preserves_steps(provider):
    thought_step = make_step(
        "thought",
        summary="I should search the incident logs.",
    )

    function_call_step = make_step(
        "function_call",
        id="call-456",
        name="search_logs",
        arguments={"query": "connection timeout"},
    )

    provider._client.aio.interactions.create.return_value = (
        make_response(
            output_text="",
            steps=[
                thought_step,
                function_call_step,
            ],
        )
    )

    request = GenerationRequest(
        system_prompt="Investigate the incident.",
        user_prompt="Find connection errors.",
        tools=[
            {
                "type": "function",
                "function": {
                    "name": "search_logs",
                    "description": "Search logs.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "query": {"type": "string"}
                        },
                    },
                },
            }
        ],
    )

    result = await provider.generate("test-model", request)

    assert len(result.tool_calls) == 1
    assert result.tool_calls[0].id == "call-456"
    assert result.tool_calls[0].name == "search_logs"

    # Thought and function-call steps must be preserved.
    assert result.provider_context["history"][-2:] == [
        thought_step,
        function_call_step,
    ]

    call_args = (
        provider._client.aio.interactions.create.call_args.kwargs
    )

    assert call_args["store"] is False
    assert call_args["tools"][0]["name"] == "search_logs"


@pytest.mark.anyio
async def test_generate_rejects_empty_response_without_tool_calls(provider):
    provider._client.aio.interactions.create.return_value = (
        make_response(output_text="", steps=[])
    )

    request = GenerationRequest(
        system_prompt="Investigate.",
        user_prompt="Check the incident.",
    )

    with pytest.raises(ProviderError):
        await provider.generate("test-model", request)