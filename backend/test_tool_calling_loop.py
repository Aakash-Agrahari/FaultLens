import asyncio

from app.ai.providers.base import (
    GenerationRequest,
    GenerationResult,
    ToolCall,
)
from app.ai.tools.tool_registry import ToolRegistry
from app.ai.tools.tool_executor import ToolExecutor
from app.ai.tools.tool_calling_loop import ToolCallingLoop


def search_logs(keyword: str):
    return {
        "matches": [
            "Database connection timeout",
            "Connection pool exhausted",
        ],
        "keyword": keyword,
    }


async def test_tool_calling_loop():

    registry = ToolRegistry()

    registry.register(
        name="search_logs",
        description="Search incident logs.",
        parameters={
            "type": "object",
            "properties": {
                "keyword": {"type": "string"}
            },
            "required": ["keyword"],
        },
        function=search_logs,
    )

    executor = ToolExecutor(registry)

    # Simulate two LLM responses.
    simulated_responses = [
        GenerationResult(
            content="",
            provider="mock",
            model="mock-model",
            finish_reason="tool_calls",
            tool_calls=[
                ToolCall(
                    id="call_001",
                    name="search_logs",
                    arguments={
                        "keyword": "database timeout"
                    },
                )
            ],
        ),
        GenerationResult(
            content=(
                "Investigation complete. The likely cause "
                "is database connection pool exhaustion."
            ),
            provider="mock",
            model="mock-model",
            finish_reason="stop",
        ),
    ]

    received_requests = []

    async def fake_generate(
        request: GenerationRequest,
    ) -> GenerationResult:

        received_requests.append(request)

        return simulated_responses.pop(0)

    loop = ToolCallingLoop(
        registry=registry,
        executor=executor,
        generate=fake_generate,
        max_iterations=5,
    )

    result = await loop.run(
        system_prompt="You are a FaultLens investigation agent.",
        user_prompt="Investigate the database timeout incident.",
    )

    # TEST 1: Tool was executed.
    assert len(result.tool_results) == 1
    assert result.tool_results[0].success is True

    print("TEST 1 PASSED: Requested tool executed.")

    # TEST 2: LLM was called twice.
    assert len(received_requests) == 2

    print("TEST 2 PASSED: LLM called again after tool execution.")

    # TEST 3: Tool result was added to conversation history.
    second_request = received_requests[1]

    tool_messages = [
        message
        for message in second_request.messages
        if message["role"] == "tool"
    ]

    assert len(tool_messages) == 1
    assert tool_messages[0]["tool_call_id"] == "call_001"

    print("TEST 3 PASSED: Tool result preserved in history.")

    # TEST 4: Assistant tool-call message was preserved.
    assistant_messages = [
        message
        for message in second_request.messages
        if message["role"] == "assistant"
    ]

    assert len(assistant_messages) == 1
    assert assistant_messages[0]["tool_calls"][0]["id"] == "call_001"

    print("TEST 4 PASSED: Assistant tool-call history preserved.")

    # TEST 5: Final LLM response returned.
    assert result.response is not None
    assert "connection pool exhaustion" in result.response.content

    print("TEST 5 PASSED: Final investigation response returned.")

    # TEST 6: Correct completion status.
    assert result.stop_reason == "completed"
    assert result.iterations == 1

    print("TEST 6 PASSED: Workflow completed correctly.")

    print("\nAll Tool Calling Loop tests passed!")


if __name__ == "__main__":
    asyncio.run(test_tool_calling_loop())
