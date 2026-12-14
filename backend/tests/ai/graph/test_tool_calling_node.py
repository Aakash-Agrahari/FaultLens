from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest

from app.ai.graph.nodes import create_tool_calling_node
from app.ai.tools.tool_calling_loop import ToolCallingResult


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.mark.anyio
async def test_tool_calling_node_runs_successfully():
    tool_loop = SimpleNamespace(
        run=AsyncMock(
            return_value=ToolCallingResult(
                response=SimpleNamespace(
                    content="Database connection timeout detected.",
                    provider="mock",
                    model="mock-model",
                    usage={"input_tokens": 10, "output_tokens": 20},
                    finish_reason="stop",
                    tool_calls=[],
                    provider_context=None,
                ),
                iterations=1,
                tool_results=[
                    SimpleNamespace(
                        tool_call_id="call-1",
                        tool_name="get_incident_logs",
                        success=True,
                        result={"total_entries": 5},
                        error=None,
                        approval_required=False,
                    )
                ],
                messages=[
                    {"role": "user", "content": "Investigate incident"}
                ],
                stop_reason="completed",
            )
        )
    )

    node = create_tool_calling_node(tool_loop)

    result = await node({
        "incident_id": uuid4(),
        "tool_system_prompt": "You are an incident investigator.",
        "tool_user_prompt": "Investigate the database incident.",
    })

    assert result["tool_stop_reason"] == "completed"
    assert result["tool_iterations"] == 1
    assert result["tool_response"]["content"] == (
        "Database connection timeout detected."
    )
    assert result["tool_results"][0]["tool_name"] == (
        "get_incident_logs"
    )
    tool_loop.run.assert_awaited_once()


@pytest.mark.anyio
async def test_tool_calling_node_rejects_missing_system_prompt():
    tool_loop = SimpleNamespace(run=AsyncMock())
    node = create_tool_calling_node(tool_loop)

    with pytest.raises(
        ValueError,
        match="tool_system_prompt is required",
    ):
        await node({
            "tool_user_prompt": "Investigate the incident."
        })

    tool_loop.run.assert_not_awaited()


@pytest.mark.anyio
async def test_tool_calling_node_rejects_missing_user_prompt():
    tool_loop = SimpleNamespace(run=AsyncMock())
    node = create_tool_calling_node(tool_loop)

    with pytest.raises(
        ValueError,
        match="tool_user_prompt is required",
    ):
        await node({
            "tool_system_prompt": "You are an investigator."
        })

    tool_loop.run.assert_not_awaited()


@pytest.mark.anyio
async def test_tool_calling_node_preserves_approval_state():
    tool_loop = SimpleNamespace(
        run=AsyncMock(
            return_value=ToolCallingResult(
                response=None,
                iterations=0,
                stop_reason="approval_required",
                pending_approval_tool_calls=["call-123"],
                error=None,
            )
        )
    )

    node = create_tool_calling_node(tool_loop)

    result = await node({
        "tool_system_prompt": "System prompt",
        "tool_user_prompt": "Investigate incident",
    })

    assert result["tool_stop_reason"] == "approval_required"
    assert result["pending_approval_tool_calls"] == ["call-123"]
    assert result["tool_response"] is None


@pytest.mark.anyio
async def test_tool_calling_node_preserves_loop_error():
    tool_loop = SimpleNamespace(
        run=AsyncMock(
            return_value=ToolCallingResult(
                response=None,
                iterations=1,
                stop_reason="invalid_tool_call",
                error="Invalid tool arguments.",
            )
        )
    )

    node = create_tool_calling_node(tool_loop)

    result = await node({
        "tool_system_prompt": "System prompt",
        "tool_user_prompt": "Investigate incident",
    })

    assert result["tool_stop_reason"] == "invalid_tool_call"
    assert result["tool_error"] == "Invalid tool arguments."
