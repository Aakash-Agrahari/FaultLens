import uuid
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from app.ai.tools.tool_calling_loop import (
    ToolCall,
    ToolCallingResult,
)
from app.services.approval_service import _arguments_hash
import app.services.approval_resume_service as service


def make_tool_call():
    return ToolCall(
        id="call-123",
        name="restart_service",
        arguments={"service": "api"},
    )


def make_previous_result():
    return ToolCallingResult(
        response=None,
        iterations=1,
        tool_results=[],
        messages=[],
        stop_reason="approval_required",
        pending_approval_tool_calls=["call-123"],
        pending_tool_calls=[make_tool_call()],
        provider_context=None,
        error=None,
    )


def make_checkpoint():
    return SimpleNamespace(
        id=uuid.uuid4(),
        incident_id=uuid.uuid4(),
        status="awaiting_approval",
    )


def make_approval(status="approved"):
    call = make_tool_call()

    return SimpleNamespace(
        tool_call_id=call.id,
        tool_name=call.name,
        arguments_hash=_arguments_hash(call.arguments),
        status=status,
    )


class FakeScalars:
    def __init__(self, rows):
        self.rows = rows

    def all(self):
        return self.rows


class FakeDB:
    def __init__(self, approval_rows):
        self.approval_rows = approval_rows

    def get(self, model, checkpoint_id):
        return checkpoint

    def scalars(self, statement):
        return FakeScalars(self.approval_rows)


@pytest.fixture
def checkpoint():
    return make_checkpoint()


@pytest.fixture
def setup_resume(monkeypatch, checkpoint):
    previous_result = make_previous_result()

    db = FakeDB([make_approval()])

    monkeypatch.setattr(
        service,
        "restore_tool_calling_result",
        lambda item: (
            "System prompt",
            "Investigate incident",
            previous_result,
        ),
    )

    monkeypatch.setattr(
        service,
        "claim_pending_checkpoint",
        lambda db, checkpoint_id: checkpoint,
    )

    resumed_calls = []

    async def fake_resume(**kwargs):
        resumed_calls.append(kwargs)

        return ToolCallingResult(
            response=None,
            iterations=2,
            tool_results=[],
            messages=[],
            stop_reason="completed",
            pending_approval_tool_calls=[],
            pending_tool_calls=[],
            provider_context=None,
            error=None,
        )

    tool_loop = SimpleNamespace(
        resume=AsyncMock(side_effect=fake_resume)
    )

    state = {
        "db": db,
        "checkpoint": checkpoint,
        "previous_result": previous_result,
        "tool_loop": tool_loop,
        "resumed_calls": resumed_calls,
        "resumed": [],
        "failed": [],
    }

    monkeypatch.setattr(
        service,
        "mark_checkpoint_resumed",
        lambda db, checkpoint_id: state["resumed"].append(
            checkpoint_id
        ),
    )

    monkeypatch.setattr(
        service,
        "mark_checkpoint_failed",
        lambda db, checkpoint_id: state["failed"].append(
            checkpoint_id
        ),
    )

    return state


@pytest.mark.anyio
async def test_successfully_resumes_approved_investigation(
    setup_resume,
):
    state = setup_resume

    result = await service.resume_approved_investigation(
        db=state["db"],
        checkpoint_id=state["checkpoint"].id,
        tool_loop=state["tool_loop"],
    )

    assert result.stop_reason == "completed"

    state["tool_loop"].resume.assert_awaited_once()

    call_kwargs = state["resumed_calls"][0]

    assert call_kwargs["approval_decisions"] == {
        "call-123": True
    }

    assert state["resumed"] == [state["checkpoint"].id]
    assert state["failed"] == []


@pytest.mark.anyio
async def test_rejected_approval_is_passed_as_false(
    setup_resume,
):
    state = setup_resume

    state["db"].approval_rows = [
        make_approval(status="rejected")
    ]

    await service.resume_approved_investigation(
        db=state["db"],
        checkpoint_id=state["checkpoint"].id,
        tool_loop=state["tool_loop"],
    )

    call_kwargs = state["resumed_calls"][0]

    assert call_kwargs["approval_decisions"] == {
        "call-123": False
    }


@pytest.mark.anyio
async def test_pending_approval_prevents_resume(
    setup_resume,
):
    state = setup_resume

    state["db"].approval_rows = [
        make_approval(status="pending")
    ]

    with pytest.raises(
        ValueError,
        match="All approval requests must be decided first",
    ):
        await service.resume_approved_investigation(
            db=state["db"],
            checkpoint_id=state["checkpoint"].id,
            tool_loop=state["tool_loop"],
        )

    state["tool_loop"].resume.assert_not_awaited()
    assert state["resumed"] == []


@pytest.mark.anyio
async def test_invalid_approval_arguments_prevent_resume(
    setup_resume,
):
    state = setup_resume

    approval = make_approval()
    approval.arguments_hash = "invalid-hash"

    state["db"].approval_rows = [approval]

    with pytest.raises(
        ValueError,
        match="Approval arguments do not match",
    ):
        await service.resume_approved_investigation(
            db=state["db"],
            checkpoint_id=state["checkpoint"].id,
            tool_loop=state["tool_loop"],
        )

    state["tool_loop"].resume.assert_not_awaited()


@pytest.mark.anyio
async def test_checkpoint_cannot_be_resumed_twice(
    setup_resume,
):
    state = setup_resume

    state["checkpoint"].status = "resumed"

    with pytest.raises(
        ValueError,
        match="cannot be resumed",
    ):
        await service.resume_approved_investigation(
            db=state["db"],
            checkpoint_id=state["checkpoint"].id,
            tool_loop=state["tool_loop"],
        )

    state["tool_loop"].resume.assert_not_awaited()


@pytest.mark.anyio
async def test_failed_tool_loop_marks_checkpoint_failed(
    setup_resume,
):
    state = setup_resume

    async def fail_resume(**kwargs):
        raise RuntimeError("Tool execution failed")

    state["tool_loop"].resume = AsyncMock(
        side_effect=fail_resume
    )

    with pytest.raises(
        RuntimeError,
        match="Tool execution failed",
    ):
        await service.resume_approved_investigation(
            db=state["db"],
            checkpoint_id=state["checkpoint"].id,
            tool_loop=state["tool_loop"],
        )

    assert state["failed"] == [state["checkpoint"].id]
    assert state["resumed"] == []
