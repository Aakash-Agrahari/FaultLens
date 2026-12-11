from types import SimpleNamespace

import pytest

from app.ai.providers.base import GenerationResult, ToolCall
from app.ai.tools.tool_calling_loop import ToolCallingLoop


@pytest.fixture
def anyio_backend():
    return "asyncio"


class FakeRegistry:
    def __init__(self, tools=None):
        self.tools = tools or {}

    def get_tool_definitions(self):
        return []

    def get_tool(self, name):
        return self.tools.get(name)


class FakeExecutor:
    def __init__(self):
        self.executed = []

    async def execute(self, tool_call):
        self.executed.append(tool_call)

        return SimpleNamespace(
            tool_call_id=tool_call.id,
            tool_name=tool_call.name,
            success=True,
            result={"message": "Tool executed"},
            error=None,
            approval_required=False,
        )


def make_response(content="", tool_calls=None):
    return GenerationResult(
        content=content,
        provider="test",
        model="fake-model",
        tool_calls=tool_calls or [],
    )


def make_tool(name="search_logs", call_id="call-1", arguments=None):
    return ToolCall(
        id=call_id,
        name=name,
        arguments=arguments if arguments is not None else {},
    )


def make_registered_tool(
    name,
    read_only=True,
    requires_approval=False,
):
    return SimpleNamespace(
        name=name,
        read_only=read_only,
        requires_approval=requires_approval,
    )


@pytest.mark.anyio
async def test_loop_completes_after_tool_execution():
    responses = [
        make_response(tool_calls=[make_tool()]),
        make_response("Investigation completed."),
    ]

    async def generate(request):
        return responses.pop(0)

    registry = FakeRegistry(
        {"search_logs": make_registered_tool("search_logs")}
    )
    executor = FakeExecutor()

    loop = ToolCallingLoop(
        registry=registry,
        executor=executor,
        generate=generate,
        max_iterations=3,
    )

    result = await loop.run(
        "You are an investigator.",
        "Investigate incident 123.",
    )

    assert result.stop_reason == "completed"
    assert result.response.content == "Investigation completed."
    assert result.iterations == 1
    assert len(result.tool_results) == 1
    assert len(executor.executed) == 1
    assert result.messages[-1]["role"] == "assistant"


@pytest.mark.anyio
async def test_loop_stops_when_tool_requires_approval():
    tool_call = make_tool(
        name="restart_service",
        call_id="call-approval",
    )

    async def generate(request):
        return make_response(tool_calls=[tool_call])

    registry = FakeRegistry(
        {
            "restart_service": make_registered_tool(
                "restart_service",
                read_only=False,
            )
        }
    )
    executor = FakeExecutor()

    loop = ToolCallingLoop(
        registry=registry,
        executor=executor,
        generate=generate,
    )

    result = await loop.run("System prompt", "Restart service.")

    assert result.stop_reason == "approval_required"
    assert result.pending_approval_tool_calls == ["call-approval"]
    assert result.iterations == 0
    assert executor.executed == []


@pytest.mark.anyio
async def test_approval_required_tool_prevents_entire_batch_execution():
    read_tool = make_tool(
        name="search_logs",
        call_id="call-read",
    )
    write_tool = make_tool(
        name="restart_service",
        call_id="call-write",
    )

    async def generate(request):
        return make_response(
            tool_calls=[read_tool, write_tool]
        )

    registry = FakeRegistry(
        {
            "search_logs": make_registered_tool("search_logs"),
            "restart_service": make_registered_tool(
                "restart_service",
                read_only=False,
            ),
        }
    )
    executor = FakeExecutor()

    loop = ToolCallingLoop(
        registry=registry,
        executor=executor,
        generate=generate,
    )

    result = await loop.run("System prompt", "Investigate.")

    assert result.stop_reason == "approval_required"
    assert result.pending_approval_tool_calls == ["call-write"]
    assert executor.executed == []


@pytest.mark.anyio
async def test_loop_stops_after_maximum_tool_rounds():
    responses = [
        make_response(
            tool_calls=[make_tool(call_id="call-1")]
        ),
        make_response(
            tool_calls=[make_tool(call_id="call-2")]
        ),
    ]

    async def generate(request):
        return responses.pop(0)

    registry = FakeRegistry(
        {"search_logs": make_registered_tool("search_logs")}
    )
    executor = FakeExecutor()

    loop = ToolCallingLoop(
        registry=registry,
        executor=executor,
        generate=generate,
        max_iterations=1,
    )

    result = await loop.run("System prompt", "Investigate.")

    assert result.stop_reason == "max_iterations"
    assert result.iterations == 1
    assert len(executor.executed) == 1
    assert result.response.tool_calls[0].id == "call-2"


@pytest.mark.anyio
async def test_loop_rejects_duplicate_tool_call_ids():
    calls = [
        make_tool(call_id="duplicate"),
        make_tool(call_id="duplicate"),
    ]

    async def generate(request):
        return make_response(tool_calls=calls)

    executor = FakeExecutor()

    loop = ToolCallingLoop(
        registry=FakeRegistry(),
        executor=executor,
        generate=generate,
    )

    result = await loop.run("System prompt", "Investigate.")

    assert result.stop_reason == "invalid_tool_call"
    assert "Duplicate tool call ID" in result.error
    assert executor.executed == []


@pytest.mark.anyio
async def test_loop_rejects_non_dictionary_arguments():
    invalid_call = SimpleNamespace(
        id="call-invalid",
        name="search_logs",
        arguments="not-a-dictionary",
    )

    async def generate(request):
        return make_response(tool_calls=[invalid_call])

    executor = FakeExecutor()

    loop = ToolCallingLoop(
        registry=FakeRegistry(),
        executor=executor,
        generate=generate,
    )

    result = await loop.run("System prompt", "Investigate.")

    assert result.stop_reason == "invalid_tool_call"
    assert "Expected a dictionary" in result.error
    assert executor.executed == []


@pytest.mark.anyio
async def test_loop_rejects_missing_tool_call_id():
    invalid_call = SimpleNamespace(
        id="",
        name="search_logs",
        arguments={},
    )

    async def generate(request):
        return make_response(tool_calls=[invalid_call])

    executor = FakeExecutor()

    loop = ToolCallingLoop(
        registry=FakeRegistry(),
        executor=executor,
        generate=generate,
    )

    result = await loop.run("System prompt", "Investigate.")

    assert result.stop_reason == "invalid_tool_call"
    assert "valid ID" in result.error
    assert executor.executed == []


def test_loop_rejects_zero_max_iterations():
    with pytest.raises(ValueError):
        ToolCallingLoop(
            registry=FakeRegistry(),
            executor=FakeExecutor(),
            generate=None,
            max_iterations=0,
        )
