import asyncio
import time

from app.ai.providers.base import ToolCall
from app.ai.tools.tool_executor import ToolExecutor
from app.ai.tools.tool_registry import ToolRegistry


def create_tool_call(name, arguments, call_id="call_001"):
    return ToolCall(
        id=call_id,
        name=name,
        arguments=arguments,
    )


def create_registry():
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
            "additionalProperties": False,
        },
        function=lambda keyword: f"Found logs for {keyword}",
    )

    return registry


def test_sync_tool_executes_successfully():
    registry = create_registry()
    executor = ToolExecutor(registry)

    result = asyncio.run(
        executor.execute(
            create_tool_call(
                "search_logs",
                {"keyword": "database"},
            )
        )
    )

    assert result.success is True
    assert result.result == "Found logs for database"
    assert result.error is None


def test_async_tool_executes_successfully():
    registry = ToolRegistry()

    async def get_incident(incident_id: int):
        return {"incident_id": incident_id}

    registry.register(
        name="get_incident",
        description="Retrieve incident information.",
        parameters={
            "type": "object",
            "properties": {
                "incident_id": {"type": "integer"}
            },
            "required": ["incident_id"],
            "additionalProperties": False,
        },
        function=get_incident,
    )

    executor = ToolExecutor(registry)

    result = asyncio.run(
        executor.execute(
            create_tool_call(
                "get_incident",
                {"incident_id": 101},
            )
        )
    )

    assert result.success is True
    assert result.result == {"incident_id": 101}


def test_unregistered_tool_is_rejected():
    executor = ToolExecutor(create_registry())

    result = asyncio.run(
        executor.execute(
            create_tool_call("delete_database", {})
        )
    )

    assert result.success is False
    assert "not registered" in result.error


def test_invalid_json_schema_arguments_are_rejected():
    executor = ToolExecutor(create_registry())

    result = asyncio.run(
        executor.execute(
            create_tool_call(
                "search_logs",
                {"keyword": 123},
            )
        )
    )

    assert result.success is False
    assert "Invalid tool arguments" in result.error


def test_missing_required_arguments_are_rejected():
    executor = ToolExecutor(create_registry())

    result = asyncio.run(
        executor.execute(
            create_tool_call("search_logs", {})
        )
    )

    assert result.success is False
    assert "Invalid tool arguments" in result.error


def test_additional_arguments_are_rejected():
    executor = ToolExecutor(create_registry())

    result = asyncio.run(
        executor.execute(
            create_tool_call(
                "search_logs",
                {
                    "keyword": "database",
                    "unexpected": "value",
                },
            )
        )
    )

    assert result.success is False
    assert "Invalid tool arguments" in result.error


def test_non_read_only_tool_requires_approval():
    registry = ToolRegistry()

    registry.register(
        name="restart_service",
        description="Restart an application service.",
        parameters={
            "type": "object",
            "properties": {},
            "additionalProperties": False,
        },
        function=lambda: "Service restarted",
        read_only=False,
    )

    executor = ToolExecutor(registry)

    result = asyncio.run(
        executor.execute(
            create_tool_call("restart_service", {})
        )
    )

    assert result.success is False
    assert result.approval_required is True
    assert "approval" in result.error.lower()


def test_approved_tool_executes_successfully():
    registry = ToolRegistry()

    registry.register(
        name="restart_service",
        description="Restart an application service.",
        parameters={
            "type": "object",
            "properties": {},
            "additionalProperties": False,
        },
        function=lambda: "Service restarted",
        read_only=False,
    )

    executor = ToolExecutor(registry)

    result = asyncio.run(
        executor.execute(
            create_tool_call("restart_service", {}),
            approved=True,
        )
    )

    assert result.success is True
    assert result.result == "Service restarted"


def test_async_tool_timeout_is_handled():
    registry = ToolRegistry()

    async def slow_tool():
        await asyncio.sleep(0.2)
        return "Completed"

    registry.register(
        name="slow_tool",
        description="A deliberately slow test tool.",
        parameters={
            "type": "object",
            "properties": {},
            "additionalProperties": False,
        },
        function=slow_tool,
        timeout_seconds=0.05,
    )

    executor = ToolExecutor(registry)

    result = asyncio.run(
        executor.execute(
            create_tool_call("slow_tool", {})
        )
    )

    assert result.success is False
    assert "timeout" in result.error.lower()


def test_sync_tool_timeout_is_handled():
    registry = ToolRegistry()

    def slow_tool():
        time.sleep(0.2)
        return "Completed"

    registry.register(
        name="slow_tool",
        description="A deliberately slow synchronous test tool.",
        parameters={
            "type": "object",
            "properties": {},
            "additionalProperties": False,
        },
        function=slow_tool,
        timeout_seconds=0.05,
    )

    executor = ToolExecutor(registry)

    result = asyncio.run(
        executor.execute(
            create_tool_call("slow_tool", {})
        )
    )

    assert result.success is False
    assert "timeout" in result.error.lower()


def test_tool_exception_is_handled():
    registry = ToolRegistry()

    def failing_tool():
        raise RuntimeError("Simulated failure")

    registry.register(
        name="failing_tool",
        description="A deliberately failing test tool.",
        parameters={
            "type": "object",
            "properties": {},
            "additionalProperties": False,
        },
        function=failing_tool,
    )

    executor = ToolExecutor(registry)

    result = asyncio.run(
        executor.execute(
            create_tool_call("failing_tool", {})
        )
    )

    assert result.success is False
    assert "RuntimeError" in result.error
