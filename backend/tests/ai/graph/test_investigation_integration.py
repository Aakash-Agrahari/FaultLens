
from uuid import uuid4

import pytest

from app.ai.graph.workflow import run_investigation
from app.ai.tools.tool_calling_loop import ToolCallingResult


@pytest.fixture
def anyio_backend():
    return "asyncio"


class FakeToolLoop:
    def __init__(self, approval_required=False):
        self.approval_required = approval_required
        self.called = False

    async def run(self, system_prompt, user_prompt):
        self.called = True

        if self.approval_required:
            return ToolCallingResult(
                response=None,
                iterations=1,
                tool_results=[],
                messages=[],
                stop_reason="approval_required",
                pending_approval_tool_calls=["call_123"],
                pending_tool_calls=[
                    {
                        "id": "call_123",
                        "name": "test_tool",
                        "arguments": {},
                    }
                ],
                provider_context=None,
                error=None,
            )

        return ToolCallingResult(
            response={"message": "Tool investigation completed"},
            iterations=1,
            tool_results=[],
            messages=[],
            stop_reason="completed",
            pending_approval_tool_calls=[],
            pending_tool_calls=[],
            provider_context=None,
            error=None,
        )


def create_fake_runners():
    calls = {
        "investigation": 0,
        "ai": 0,
    }

    def fake_investigation_runner(db, incident_id):
        calls["investigation"] += 1

        return {
            "incident_id": str(incident_id),
            "summary": "Fake rule-based investigation",
        }

    async def fake_ai_runner(db, incident_id, report):
        calls["ai"] += 1

        return {
            "incident_id": str(incident_id),
            "summary": "Fake AI investigation",
            "root_cause": "Test root cause",
        }

    return fake_investigation_runner, fake_ai_runner, calls


@pytest.mark.anyio
async def test_complete_investigation_with_tool_loop():
    incident_id = uuid4()

    fake_investigation_runner, fake_ai_runner, calls = (
        create_fake_runners()
    )

    tool_loop = FakeToolLoop()

    result = await run_investigation(
        db=None,
        incident_id=incident_id,
        tool_loop=tool_loop,
        tool_system_prompt="Test system prompt",
        tool_user_prompt="Investigate this incident",
        investigation_runner=fake_investigation_runner,
        ai_runner=fake_ai_runner,
    )

    assert result["status"] == "completed"
    assert result["result"]["incident_id"] == str(incident_id)

    assert "investigation" in result["result"]
    assert "ai_investigation" in result["result"]
    assert "tool_investigation" in result["result"]

    assert result["result"]["tool_investigation"]["stop_reason"] == "completed"

    assert calls["investigation"] == 1
    assert calls["ai"] == 1
    assert tool_loop.called is True


@pytest.mark.anyio
async def test_investigation_waits_for_tool_approval():
    incident_id = uuid4()

    fake_investigation_runner, fake_ai_runner, calls = (
        create_fake_runners()
    )

    tool_loop = FakeToolLoop(approval_required=True)

    result = await run_investigation(
        db=None,
        incident_id=incident_id,
        tool_loop=tool_loop,
        tool_system_prompt="Test system prompt",
        tool_user_prompt="Investigate this incident",
        investigation_runner=fake_investigation_runner,
        ai_runner=fake_ai_runner,
    )

    assert result["status"] == "awaiting_approval"

    tool_result = result["result"]["tool_investigation"]

    assert tool_result["stop_reason"] == "approval_required"
    assert tool_result["pending_approval_tool_calls"] == ["call_123"]

    assert calls["investigation"] == 1
    assert calls["ai"] == 1
    assert tool_loop.called is True


@pytest.mark.anyio
async def test_investigation_works_without_tool_loop():
    incident_id = uuid4()

    fake_investigation_runner, fake_ai_runner, calls = (
        create_fake_runners()
    )

    result = await run_investigation(
        db=None,
        incident_id=incident_id,
        investigation_runner=fake_investigation_runner,
        ai_runner=fake_ai_runner,
    )

    assert result["status"] == "completed"
    assert result["result"]["incident_id"] == str(incident_id)

    assert "investigation" in result["result"]
    assert "ai_investigation" in result["result"]
    assert "tool_investigation" not in result["result"]

    assert calls["investigation"] == 1
    assert calls["ai"] == 1


@pytest.mark.anyio
async def test_investigation_requires_prompts_when_tool_loop_is_provided():
    incident_id = uuid4()

    fake_investigation_runner, fake_ai_runner, _ = (
        create_fake_runners()
    )

    tool_loop = FakeToolLoop()

    with pytest.raises(
        ValueError,
        match="tool_system_prompt is required",
    ):
        await run_investigation(
            db=None,
            incident_id=incident_id,
            tool_loop=tool_loop,
            tool_system_prompt="",
            tool_user_prompt="Investigate this incident",
            investigation_runner=fake_investigation_runner,
            ai_runner=fake_ai_runner,
        )

    assert tool_loop.called is False
