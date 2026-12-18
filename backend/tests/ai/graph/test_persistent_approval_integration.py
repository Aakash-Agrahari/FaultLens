import uuid
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from app.ai.graph.nodes import create_tool_calling_node
from app.ai.tools.tool_calling_loop import ToolCallingResult


@pytest.mark.anyio
async def test_tool_calling_node_persists_approval_request(
    monkeypatch,
):
    incident_id = uuid.uuid4()
    db = MagicMock()

    tool_call = SimpleNamespace(
        id="call-123",
        name="restart_service",
        arguments={"service": "api"},
    )

    fake_result = ToolCallingResult(
        response=None,
        iterations=0,
        stop_reason="approval_required",
        pending_approval_tool_calls=["call-123"],
        pending_tool_calls=[tool_call],
    )

    tool_loop = MagicMock()

    async def fake_run(**kwargs):
        return fake_result

    tool_loop.run = fake_run

    created_requests = []

    def fake_create_approval_request(**kwargs):
        created_requests.append(kwargs)

        return SimpleNamespace(
            id=uuid.uuid4()
        )

    monkeypatch.setattr(
        "app.ai.graph.nodes.create_approval_request",
        fake_create_approval_request,
    )

    node = create_tool_calling_node(
        tool_loop=tool_loop,
        db=db,
    )

    result = await node({
        "incident_id": incident_id,
        "tool_system_prompt": "System prompt",
        "tool_user_prompt": "Investigate the incident",
    })

    assert len(created_requests) == 1

    assert created_requests[0]["incident_id"] == incident_id
    assert created_requests[0]["tool_call_id"] == "call-123"
    assert created_requests[0]["tool_name"] == "restart_service"
    assert created_requests[0]["arguments"] == {
        "service": "api"
    }

    assert len(result["approval_request_ids"]) == 1
    assert result["tool_stop_reason"] == "approval_required"


@pytest.mark.anyio
async def test_tool_calling_node_does_not_persist_read_only_calls(
    monkeypatch,
):
    incident_id = uuid.uuid4()
    db = MagicMock()

    read_only_call = SimpleNamespace(
        id="call-read",
        name="get_incident_details",
        arguments={"incident_id": str(incident_id)},
    )

    fake_result = ToolCallingResult(
        response=None,
        iterations=0,
        stop_reason="completed",
        pending_approval_tool_calls=[],
        pending_tool_calls=[],
    )

    tool_loop = MagicMock()

    async def fake_run(**kwargs):
        return fake_result

    tool_loop.run = fake_run

    create_mock = MagicMock()

    monkeypatch.setattr(
        "app.ai.graph.nodes.create_approval_request",
        create_mock,
    )

    node = create_tool_calling_node(
        tool_loop=tool_loop,
        db=db,
    )

    result = await node({
        "incident_id": incident_id,
        "tool_system_prompt": "System prompt",
        "tool_user_prompt": "Investigate",
    })

    create_mock.assert_not_called()
    assert result["approval_request_ids"] == []


@pytest.fixture
def anyio_backend():
    return "asyncio"
