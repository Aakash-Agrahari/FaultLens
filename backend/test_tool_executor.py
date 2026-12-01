import asyncio

from app.ai.providers.base import ToolCall
from app.ai.tools.tool_registry import ToolRegistry
from app.ai.tools.tool_executor import ToolExecutor


def search_logs(keyword: str):
    return {
        "keyword": keyword,
        "matches": [
            "Database connection timeout",
            "Database connection failed",
        ],
    }


async def get_incident(incident_id: int):
    return {
        "incident_id": incident_id,
        "status": "investigating",
    }


def failing_tool():
    raise RuntimeError("Simulated tool failure")


async def test_tool_executor():

    registry = ToolRegistry()

    # Register synchronous tool.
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

    # Register asynchronous tool.
    registry.register(
        name="get_incident",
        description="Retrieve an incident.",
        parameters={
            "type": "object",
            "properties": {
                "incident_id": {"type": "integer"}
            },
            "required": ["incident_id"],
        },
        function=get_incident,
    )

    # Register a tool that raises an exception.
    registry.register(
        name="failing_tool",
        description="Simulate a tool failure.",
        parameters={
            "type": "object",
            "properties": {},
        },
        function=failing_tool,
    )

    executor = ToolExecutor(registry)

    # TEST 1: Execute synchronous tool.
    result = await executor.execute(
        ToolCall(
            id="call_001",
            name="search_logs",
            arguments={"keyword": "database timeout"},
        )
    )

    assert result.success is True
    assert result.tool_call_id == "call_001"
    assert result.result["keyword"] == "database timeout"

    print("TEST 1 PASSED: Synchronous tool executed.")

    # TEST 2: Execute asynchronous tool.
    result = await executor.execute(
        ToolCall(
            id="call_002",
            name="get_incident",
            arguments={"incident_id": 101},
        )
    )

    assert result.success is True
    assert result.result["incident_id"] == 101

    print("TEST 2 PASSED: Asynchronous tool executed.")

    # TEST 3: Reject unregistered tool.
    result = await executor.execute(
        ToolCall(
            id="call_003",
            name="delete_database",
            arguments={},
        )
    )

    assert result.success is False
    assert "not registered" in result.error

    print("TEST 3 PASSED: Unregistered tool rejected.")

    # TEST 4: Reject invalid arguments.
    result = await executor.execute(
        ToolCall(
            id="call_004",
            name="search_logs",
            arguments={},
        )
    )

    assert result.success is False
    assert "Invalid tool arguments" in result.error

    print("TEST 4 PASSED: Invalid arguments rejected.")

    # TEST 5: Handle tool execution failure.
    result = await executor.execute(
        ToolCall(
            id="call_005",
            name="failing_tool",
            arguments={},
        )
    )

    assert result.success is False
    assert "Simulated tool failure" in result.error

    print("TEST 5 PASSED: Tool execution errors handled.")

    print("\nAll Tool Executor tests passed!")


if __name__ == "__main__":
    asyncio.run(test_tool_executor())
