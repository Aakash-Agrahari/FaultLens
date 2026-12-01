import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

from app.ai.providers.base import GenerationRequest
from app.ai.providers.groq_provider import GroqProvider


async def test_groq_tool_call_response():

    provider = GroqProvider()

    # Mock a Groq tool-call response
    mocked_tool_call = SimpleNamespace(
        id="call_123",
        function=SimpleNamespace(
            name="search_logs",
            arguments='{"keyword": "database timeout"}',
        ),
    )

    mocked_message = SimpleNamespace(
        content=None,
        tool_calls=[mocked_tool_call],
    )

    mocked_choice = SimpleNamespace(
        message=mocked_message,
        finish_reason="tool_calls",
    )

    mocked_response = SimpleNamespace(
        choices=[mocked_choice],
        usage=SimpleNamespace(
            prompt_tokens=100,
            completion_tokens=20,
            total_tokens=120,
        ),
    )

    # Mock the API response wrapper
    mocked_raw_response = AsyncMock()

    mocked_raw_response.headers = {}
    mocked_raw_response.parse.return_value = mocked_response

    # Replace the provider's API call
    provider._client.chat.completions.with_raw_response.create = (
        AsyncMock(return_value=mocked_raw_response)
    )

    request = GenerationRequest(
        system_prompt="You are an incident investigation agent.",
        user_prompt="Investigate database timeout errors.",
        tools=[
            {
                "name": "search_logs",
                "description": "Search incident logs.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "keyword": {
                            "type": "string"
                        }
                    },
                    "required": ["keyword"],
                },
            }
        ],
    )

    result = await provider.generate(
        model_id="mock-model",
        request=request,
    )

    assert result.content == ""
    assert len(result.tool_calls) == 1

    tool_call = result.tool_calls[0]

    assert tool_call.id == "call_123"
    assert tool_call.name == "search_logs"
    assert tool_call.arguments == {
        "keyword": "database timeout"
    }

    assert result.finish_reason == "tool_calls"

    print("TEST PASSED: GroqProvider successfully parsed tool calls.")
    print("Tool name:", tool_call.name)
    print("Tool arguments:", tool_call.arguments)


asyncio.run(test_groq_tool_call_response())