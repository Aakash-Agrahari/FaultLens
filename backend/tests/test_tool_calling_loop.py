from types import SimpleNamespace

import pytest

from app.ai.providers.base import GenerationResult, ToolCall
from app.ai.tools.tool_calling_loop import ToolCallingLoop
from app.ai.tools.tool_executor import ToolExecutor
from app.ai.tools.tool_registry import ToolRegistry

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

    async def execute(self, tool_call, approved=False):
        self.executed.append((tool_call, approved))

        return SimpleNamespace(
            tool_call_id=tool_call.id,
            tool_name=tool_call.name,
            success=True,
            result={"message": "Tool executed"},
            error=None,
            approval_required=False,
        )


def make_response(
    content="",
    tool_calls=None,
    provider_context=None,
):
    return GenerationResult(
        content=content,
        provider="test",
        model="fake-model",
        tool_calls=tool_calls or [],
        provider_context=provider_context,
    )


def make_tool(
    name="search_logs",
    call_id="call-1",
    arguments=None,
):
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


def make_loop(responses, registry=None, executor=None, max_iterations=5):
    captured_requests = []

    async def generate(request):
        captured_requests.append(request)

        if not responses:
            raise AssertionError("Unexpected additional generation request.")

        return responses.pop(0)

    loop = ToolCallingLoop(
        registry=registry or FakeRegistry(),
        executor=executor or FakeExecutor(),
        generate=generate,
        max_iterations=max_iterations,
    )

    return loop, captured_requests


# ---------------------------------------------------------
# Existing tool-calling tests
# ---------------------------------------------------------

@pytest.mark.anyio
async def test_loop_completes_after_tool_execution():
    responses = [
        make_response(tool_calls=[make_tool()]),
        make_response("Investigation completed."),
    ]

    registry = FakeRegistry(
        {"search_logs": make_registered_tool("search_logs")}
    )
    executor = FakeExecutor()

    loop, _ = make_loop(
        responses,
        registry=registry,
        executor=executor,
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

    responses = [make_response(tool_calls=[tool_call])]

    registry = FakeRegistry(
        {
            "restart_service": make_registered_tool(
                "restart_service",
                read_only=False,
            )
        }
    )
    executor = FakeExecutor()

    loop, _ = make_loop(
        responses,
        registry=registry,
        executor=executor,
    )

    result = await loop.run("System prompt", "Restart service.")

    assert result.stop_reason == "approval_required"
    assert result.pending_approval_tool_calls == ["call-approval"]
    assert result.iterations == 0
    assert executor.executed == []
    assert len(result.pending_tool_calls) == 1


@pytest.mark.anyio
async def test_approval_required_tool_prevents_initial_batch_execution():
    read_tool = make_tool(
        name="search_logs",
        call_id="call-read",
    )
    write_tool = make_tool(
        name="restart_service",
        call_id="call-write",
    )

    responses = [
        make_response(tool_calls=[read_tool, write_tool])
    ]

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

    loop, _ = make_loop(
        responses,
        registry=registry,
        executor=executor,
    )

    result = await loop.run("System prompt", "Investigate.")

    assert result.stop_reason == "approval_required"
    assert result.pending_approval_tool_calls == ["call-write"]
    assert len(result.pending_tool_calls) == 2
    assert executor.executed == []


@pytest.mark.anyio
async def test_loop_stops_after_maximum_tool_rounds():
    responses = [
        make_response(tool_calls=[make_tool(call_id="call-1")]),
        make_response(tool_calls=[make_tool(call_id="call-2")]),
    ]

    registry = FakeRegistry(
        {"search_logs": make_registered_tool("search_logs")}
    )
    executor = FakeExecutor()

    loop, _ = make_loop(
        responses,
        registry=registry,
        executor=executor,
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

    responses = [make_response(tool_calls=calls)]
    executor = FakeExecutor()

    loop, _ = make_loop(
        responses,
        executor=executor,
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

    responses = [make_response(tool_calls=[invalid_call])]
    executor = FakeExecutor()

    loop, _ = make_loop(
        responses,
        executor=executor,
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

    responses = [make_response(tool_calls=[invalid_call])]
    executor = FakeExecutor()

    loop, _ = make_loop(
        responses,
        executor=executor,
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


# ---------------------------------------------------------
# Phase 4.5: Approval and resumption tests
# ---------------------------------------------------------

@pytest.mark.anyio
async def test_resume_executes_tool_after_approval():
    tool_call = make_tool(
        name="restart_service",
        call_id="call-restart",
    )

    responses = [
        make_response(
            tool_calls=[tool_call],
            provider_context={"session": "session-123"},
        ),
        make_response("Service restart completed."),
    ]

    registry = FakeRegistry(
        {
            "restart_service": make_registered_tool(
                "restart_service",
                read_only=False,
            )
        }
    )
    executor = FakeExecutor()

    loop, captured_requests = make_loop(
        responses,
        registry=registry,
        executor=executor,
    )

    paused = await loop.run("System prompt", "Restart service.")

    assert paused.stop_reason == "approval_required"
    assert executor.executed == []

    resumed = await loop.resume(
        system_prompt="System prompt",
        user_prompt="Restart service.",
        previous_result=paused,
        approval_decisions={"call-restart": True},
    )

    assert resumed.stop_reason == "completed"
    assert resumed.response.content == "Service restart completed."
    assert len(executor.executed) == 1

    executed_call, approved = executor.executed[0]
    assert executed_call.id == "call-restart"
    assert approved is True

    assert resumed.iterations == 1
    assert resumed.messages[-1]["role"] == "assistant"
    assert len(captured_requests) == 2


@pytest.mark.anyio
async def test_resume_rejects_tool_when_approval_is_denied():
    tool_call = make_tool(
        name="restart_service",
        call_id="call-reject",
    )

    responses = [
        make_response(tool_calls=[tool_call]),
        make_response("The requested action was not approved."),
    ]

    registry = FakeRegistry(
        {
            "restart_service": make_registered_tool(
                "restart_service",
                read_only=False,
            )
        }
    )
    executor = FakeExecutor()

    loop, _ = make_loop(
        responses,
        registry=registry,
        executor=executor,
    )

    paused = await loop.run("System prompt", "Restart service.")

    resumed = await loop.resume(
        system_prompt="System prompt",
        user_prompt="Restart service.",
        previous_result=paused,
        approval_decisions={"call-reject": False},
    )

    assert resumed.stop_reason == "completed"
    assert executor.executed == []

    rejection_result = next(
        result
        for result in resumed.tool_results
        if result.tool_call_id == "call-reject"
    )

    assert rejection_result.success is False
    assert "rejected" in rejection_result.error.lower()


@pytest.mark.anyio
async def test_resume_preserves_unresolved_approval_requests():
    tool_call = make_tool(
        name="restart_service",
        call_id="call-pending",
    )

    responses = [
        make_response(tool_calls=[tool_call]),
        make_response("Action completed after approval."),
    ]

    registry = FakeRegistry(
        {
            "restart_service": make_registered_tool(
                "restart_service",
                read_only=False,
            )
        }
    )
    executor = FakeExecutor()

    loop, _ = make_loop(
        responses,
        registry=registry,
        executor=executor,
    )

    paused = await loop.run("System prompt", "Restart service.")

    partially_resumed = await loop.resume(
        system_prompt="System prompt",
        user_prompt="Restart service.",
        previous_result=paused,
        approval_decisions={},
    )

    assert partially_resumed.stop_reason == "approval_required"
    assert partially_resumed.pending_approval_tool_calls == [
        "call-pending"
    ]
    assert executor.executed == []

    resumed = await loop.resume(
        system_prompt="System prompt",
        user_prompt="Restart service.",
        previous_result=partially_resumed,
        approval_decisions={"call-pending": True},
    )

    assert resumed.stop_reason == "completed"
    assert len(executor.executed) == 1


@pytest.mark.anyio
async def test_resume_preserves_messages_and_provider_context():
    tool_call = make_tool(
        name="restart_service",
        call_id="call-context",
    )

    original_context = {
        "session_id": "session-456",
        "provider_state": "preserved",
    }

    responses = [
        make_response(
            tool_calls=[tool_call],
            provider_context=original_context,
        ),
        make_response("Investigation resumed successfully."),
    ]

    registry = FakeRegistry(
        {
            "restart_service": make_registered_tool(
                "restart_service",
                read_only=False,
            )
        }
    )
    executor = FakeExecutor()

    loop, captured_requests = make_loop(
        responses,
        registry=registry,
        executor=executor,
    )

    paused = await loop.run("System prompt", "Restart service.")

    original_message_count = len(paused.messages)

    resumed = await loop.resume(
        system_prompt="System prompt",
        user_prompt="Restart service.",
        previous_result=paused,
        approval_decisions={"call-context": True},
    )

    assert resumed.stop_reason == "completed"
    assert len(resumed.messages) > original_message_count

    resumed_request = captured_requests[-1]

    assert resumed_request.provider_context == original_context
    assert resumed_request.messages[:original_message_count] == (
        paused.messages
    )

    assert any(
        message.get("tool_call_id") == "call-context"
        for message in resumed_request.messages
    )


@pytest.mark.anyio
async def test_resume_handles_read_only_and_sensitive_calls():
    read_call = make_tool(
        name="search_logs",
        call_id="call-read",
    )
    write_call = make_tool(
        name="restart_service",
        call_id="call-write",
    )

    responses = [
        make_response(tool_calls=[read_call, write_call]),
        make_response("Investigation completed."),
    ]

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

    loop, _ = make_loop(
        responses,
        registry=registry,
        executor=executor,
    )

    paused = await loop.run("System prompt", "Investigate.")

    assert paused.stop_reason == "approval_required"
    assert executor.executed == []

    resumed = await loop.resume(
        system_prompt="System prompt",
        user_prompt="Investigate.",
        previous_result=paused,
        approval_decisions={"call-write": True},
    )

    assert resumed.stop_reason == "completed"
    assert len(executor.executed) == 2

    executed_ids = {
        call.id for call, _ in executor.executed
    }

    assert executed_ids == {"call-read", "call-write"}

    approval_by_id = {
        call.id: approved
        for call, approved in executor.executed
    }

    assert approval_by_id["call-read"] is False
    assert approval_by_id["call-write"] is True


@pytest.mark.anyio
async def test_resume_rejects_unknown_approval_id():
    tool_call = make_tool(
        name="restart_service",
        call_id="call-known",
    )

    responses = [make_response(tool_calls=[tool_call])]

    registry = FakeRegistry(
        {
            "restart_service": make_registered_tool(
                "restart_service",
                read_only=False,
            )
        }
    )
    executor = FakeExecutor()

    loop, _ = make_loop(
        responses,
        registry=registry,
        executor=executor,
    )

    paused = await loop.run("System prompt", "Restart service.")

    with pytest.raises(ValueError, match="unknown or non-pending"):
        await loop.resume(
            system_prompt="System prompt",
            user_prompt="Restart service.",
            previous_result=paused,
            approval_decisions={"unknown-call": True},
        )

    assert executor.executed == []


@pytest.mark.anyio
async def test_resume_rejects_non_boolean_approval_decision():
    tool_call = make_tool(
        name="restart_service",
        call_id="call-invalid-approval",
    )

    responses = [make_response(tool_calls=[tool_call])]

    registry = FakeRegistry(
        {
            "restart_service": make_registered_tool(
                "restart_service",
                read_only=False,
            )
        }
    )
    executor = FakeExecutor()

    loop, _ = make_loop(
        responses,
        registry=registry,
        executor=executor,
    )

    paused = await loop.run("System prompt", "Restart service.")

    with pytest.raises(ValueError, match="boolean"):
        await loop.resume(
            system_prompt="System prompt",
            user_prompt="Restart service.",
            previous_result=paused,
            approval_decisions={"call-invalid-approval": "yes"},
        )

    assert executor.executed == []


@pytest.mark.anyio
async def test_resume_rejects_result_that_is_not_awaiting_approval():
    responses = [make_response("No tool calls needed.")]

    loop, _ = make_loop(responses)

    completed = await loop.run("System prompt", "Investigate.")

    with pytest.raises(ValueError, match="awaiting approval"):
        await loop.resume(
            system_prompt="System prompt",
            user_prompt="Investigate.",
            previous_result=completed,
            approval_decisions={},
        )


def test_unknown_tool_does_not_require_approval():
    registry = ToolRegistry()
    executor = ToolExecutor(registry)

    loop = ToolCallingLoop(
        registry=registry,
        executor=executor,
        generate=None,
    )

    tool_call = ToolCall(
        id="call_unknown_1",
        name="unknown_tool",
        arguments={},
    )

    assert loop._requires_approval([tool_call]) == []
    assert loop._is_approval_required(tool_call) is False

@pytest.mark.anyio
async def test_unknown_tool_is_rejected_by_executor():
    registry = ToolRegistry()
    executor = ToolExecutor(registry)

    tool_call = ToolCall(
        id="call_unknown_2",
        name="unknown_tool",
        arguments={},
    )

    result = await executor.execute(tool_call)

    assert result.success is False
    assert result.tool_call_id == "call_unknown_2"
    assert "not registered" in result.error