import json
import uuid

from dataclasses import asdict, is_dataclass
from datetime import date, datetime
from types import SimpleNamespace
from typing import Any

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.ai.providers.base import GenerationResult, ToolCall
from app.ai.tools.tool_calling_loop import ToolCallingResult
from app.ai.tools.tool_executor import ToolExecutionResult
from app.models.investigation_checkpoint import InvestigationCheckpoint

def _to_json_safe(value: Any) -> Any:
    """Convert supported values into strict JSON-compatible data."""

    if value is None or isinstance(value, (str, int, bool)):
        return value

    if isinstance(value, float):
        if value != value or value in (float("inf"), float("-inf")):
            raise ValueError("Non-finite numbers cannot be checkpointed.")
        return value

    if isinstance(value, (uuid.UUID, datetime, date)):
        return str(value)

    if is_dataclass(value) and not isinstance(value, type):
        return _to_json_safe(asdict(value))

    if isinstance(value, SimpleNamespace):
        return _to_json_safe(vars(value))

    if isinstance(value, dict):
        result = {}

        for key, item in value.items():
            if not isinstance(key, str):
                raise TypeError(
                    "Checkpoint dictionary keys must be strings."
                )

            result[key] = _to_json_safe(item)

        return result

    if isinstance(value, (list, tuple)):
        return [_to_json_safe(item) for item in value]

    raise TypeError(
        f"Unsupported checkpoint value: {type(value).__name__}"
    )


def _require_dict(value: Any, field_name: str) -> dict:
    if not isinstance(value, dict):
        raise ValueError(f"Checkpoint field '{field_name}' must be an object.")
    return value


def _require_list(value: Any, field_name: str) -> list:
    if not isinstance(value, list):
        raise ValueError(f"Checkpoint field '{field_name}' must be a list.")
    return value


def _restore_tool_call(data: Any) -> ToolCall:
    data = _require_dict(data, "pending_tool_call")

    call_id = data.get("id")
    name = data.get("name")
    arguments = data.get("arguments")

    if not isinstance(call_id, str) or not call_id.strip():
        raise ValueError("Checkpoint contains an invalid tool call ID.")

    if not isinstance(name, str) or not name.strip():
        raise ValueError("Checkpoint contains an invalid tool name.")

    if not isinstance(arguments, dict):
        raise ValueError("Checkpoint tool arguments must be an object.")

    return ToolCall(
        id=call_id,
        name=name,
        arguments=arguments,
    )


def _restore_execution_result(data: Any) -> ToolExecutionResult:
    data = _require_dict(data, "tool_result")

    if not isinstance(data.get("tool_call_id"), str):
        raise ValueError("Invalid tool result call ID.")

    if not isinstance(data.get("tool_name"), str):
        raise ValueError("Invalid tool result name.")

    if not isinstance(data.get("success"), bool):
        raise ValueError("Invalid tool result success value.")

    if not isinstance(data.get("approval_required", False), bool):
        raise ValueError("Invalid approval_required value.")

    return ToolExecutionResult(
        tool_call_id=data["tool_call_id"],
        tool_name=data["tool_name"],
        success=data["success"],
        result=data.get("result"),
        error=data.get("error"),
        approval_required=data.get("approval_required", False),
    )


def _restore_generation_result(data: Any) -> GenerationResult | None:
    if data is None:
        return None

    data = _require_dict(data, "response")

    for field_name in ("content", "provider", "model"):
        if not isinstance(data.get(field_name), str):
            raise ValueError(
                f"Checkpoint response has an invalid '{field_name}'."
            )

    usage = data.get("usage", {})
    rate_limits = data.get("rate_limits", {})
    tool_calls_data = data.get("tool_calls", [])

    if not isinstance(usage, dict):
        raise ValueError("Checkpoint response usage must be an object.")

    if not isinstance(rate_limits, dict):
        raise ValueError("Checkpoint response rate_limits must be an object.")

    tool_calls = [
        _restore_tool_call(item)
        for item in _require_list(tool_calls_data, "response.tool_calls")
    ]

    return GenerationResult(
        content=data["content"],
        provider=data["provider"],
        model=data["model"],
        usage=usage,
        finish_reason=data.get("finish_reason"),
        rate_limits=rate_limits,
        tool_calls=tool_calls,
        provider_context=data.get("provider_context"),
    )


def create_investigation_checkpoint(
    db: Session,
    incident_id: uuid.UUID,
    result: ToolCallingResult,
    system_prompt: str,
    user_prompt: str,
) -> InvestigationCheckpoint:
    """Persist the complete state required to resume a paused investigation."""

    if not isinstance(incident_id, uuid.UUID):
        raise ValueError("A valid incident_id is required.")

    if not isinstance(result, ToolCallingResult):
        raise ValueError("A valid ToolCallingResult is required.")

    if result.stop_reason != "approval_required":
        raise ValueError(
            "Only investigations awaiting approval can be checkpointed."
        )

    if not result.pending_tool_calls:
        raise ValueError("No pending tool calls are available.")

    if not isinstance(system_prompt, str) or not system_prompt.strip():
        raise ValueError("A valid system prompt is required.")

    if not isinstance(user_prompt, str) or not user_prompt.strip():
        raise ValueError("A valid user prompt is required.")

    snapshot = {
        "version": 1,
        "system_prompt": system_prompt,
        "user_prompt": user_prompt,
        "response": result.response,
        "iterations": result.iterations,
        "messages": result.messages,
        "tool_results": result.tool_results,
        "pending_tool_calls": result.pending_tool_calls,
        "pending_approval_tool_calls": (
            result.pending_approval_tool_calls
        ),
        "provider_context": result.provider_context,
        "stop_reason": result.stop_reason,
        "error": result.error,
    }

    safe_snapshot = _to_json_safe(snapshot)

    # Fail before writing if the snapshot cannot be represented as strict JSON.
    json.dumps(safe_snapshot, allow_nan=False)

    checkpoint = InvestigationCheckpoint(
        id=uuid.uuid4(),
        incident_id=incident_id,
        snapshot=safe_snapshot,
        status="awaiting_approval",
    )

    db.add(checkpoint)
    db.commit()
    db.refresh(checkpoint)

    return checkpoint


def restore_tool_calling_result(
    checkpoint: InvestigationCheckpoint,
) -> tuple[str, str, ToolCallingResult]:
    """
    Reconstruct the paused tool loop from a persisted checkpoint.

    This function only restores data. It does not execute tools.
    """

    snapshot = _require_dict(
        checkpoint.snapshot,
        "snapshot",
    )

    if snapshot.get("version") != 1:
        raise ValueError("Unsupported checkpoint snapshot version.")

    if snapshot.get("stop_reason") != "approval_required":
        raise ValueError("Checkpoint is not awaiting approval.")

    system_prompt = snapshot.get("system_prompt")
    user_prompt = snapshot.get("user_prompt")

    if not isinstance(system_prompt, str) or not system_prompt.strip():
        raise ValueError("Checkpoint system prompt is invalid.")

    if not isinstance(user_prompt, str) or not user_prompt.strip():
        raise ValueError("Checkpoint user prompt is invalid.")

    iterations = snapshot.get("iterations")

    if (
        isinstance(iterations, bool)
        or not isinstance(iterations, int)
        or iterations < 0
    ):
        raise ValueError("Checkpoint iteration count is invalid.")

    messages = _require_list(snapshot.get("messages"), "messages")
    if not all(isinstance(message, dict) for message in messages):
        raise ValueError("Checkpoint messages must contain objects.")

    tool_results = [
        _restore_execution_result(item)
        for item in _require_list(
            snapshot.get("tool_results"),
            "tool_results",
        )
    ]

    pending_tool_calls = [
        _restore_tool_call(item)
        for item in _require_list(
            snapshot.get("pending_tool_calls"),
            "pending_tool_calls",
        )
    ]

    if not pending_tool_calls:
        raise ValueError("Checkpoint has no pending tool calls.")

    pending_approval_ids = _require_list(
        snapshot.get("pending_approval_tool_calls"),
        "pending_approval_tool_calls",
    )

    if not all(isinstance(item, str) for item in pending_approval_ids):
        raise ValueError("Checkpoint approval IDs are invalid.")

    pending_call_ids = [call.id for call in pending_tool_calls]

    if len(pending_call_ids) != len(set(pending_call_ids)):
        raise ValueError("Checkpoint contains duplicate tool call IDs.")

    if not set(pending_approval_ids).issubset(set(pending_call_ids)):
        raise ValueError("Checkpoint approval IDs do not match pending calls.")

    provider_context = snapshot.get("provider_context")

    if provider_context is not None and not isinstance(provider_context, dict):
        raise ValueError("Checkpoint provider context must be an object.")

    response = _restore_generation_result(snapshot.get("response"))

    result = ToolCallingResult(
        response=response,
        iterations=iterations,
        tool_results=tool_results,
        messages=messages,
        stop_reason="approval_required",
        pending_approval_tool_calls=pending_approval_ids,
        pending_tool_calls=pending_tool_calls,
        provider_context=provider_context,
        error=snapshot.get("error"),
    )

    return system_prompt, user_prompt, result


def get_checkpoint(
    db: Session,
    checkpoint_id: uuid.UUID,
) -> InvestigationCheckpoint | None:
    return db.get(InvestigationCheckpoint, checkpoint_id)


def lock_pending_checkpoint(
    db: Session,
    checkpoint_id: uuid.UUID,
) -> InvestigationCheckpoint | None:
    """Load a checkpoint under a row lock."""

    statement = (
        select(InvestigationCheckpoint)
        .where(InvestigationCheckpoint.id == checkpoint_id)
        .with_for_update()
    )

    checkpoint = db.scalar(statement)

    if checkpoint is None:
        return None

    if checkpoint.status != "awaiting_approval":
        raise ValueError(
            f"Checkpoint is already {checkpoint.status}."
        )

    return checkpoint


def claim_pending_checkpoint(
    db: Session,
    checkpoint_id: uuid.UUID,
) -> InvestigationCheckpoint | None:
    """
    Atomically claim a checkpoint for resumption.

    Returns None if the checkpoint does not exist.
    Raises ValueError if it has already been claimed or completed.
    """

    if not isinstance(checkpoint_id, uuid.UUID):
        raise ValueError("A valid checkpoint_id is required.")

    try:
        statement = (
            update(InvestigationCheckpoint)
            .where(
                InvestigationCheckpoint.id == checkpoint_id,
                InvestigationCheckpoint.status == "awaiting_approval",
            )
            .values(status="resuming")
        )

        result = db.execute(statement)

        if result.rowcount != 1:
            db.rollback()

            checkpoint = db.get(
                InvestigationCheckpoint,
                checkpoint_id,
                populate_existing=True,
            )

            if checkpoint is None:
                return None

            raise ValueError(
                f"Checkpoint cannot be resumed because its status is "
                f"'{checkpoint.status}'."
            )

        # Commit the claim before any tool execution.
        db.commit()

        checkpoint = db.get(
            InvestigationCheckpoint,
            checkpoint_id,
            populate_existing=True,
        )

        if checkpoint is None:
            raise RuntimeError("Claimed checkpoint could not be reloaded.")

        return checkpoint

    except Exception:
        db.rollback()
        raise


def mark_checkpoint_resumed(
    db: Session,
    checkpoint_id: uuid.UUID,
) -> None:
    """Mark a successfully resumed checkpoint as completed."""

    result = db.execute(
        update(InvestigationCheckpoint)
        .where(
            InvestigationCheckpoint.id == checkpoint_id,
            InvestigationCheckpoint.status == "resuming",
        )
        .values(status="resumed")
    )

    if result.rowcount != 1:
        db.rollback()
        raise ValueError(
            "Checkpoint could not be marked as resumed."
        )

    db.commit()


def mark_checkpoint_failed(
    db: Session,
    checkpoint_id: uuid.UUID,
) -> None:
    """Mark a failed resumption attempt."""

    result = db.execute(
        update(InvestigationCheckpoint)
        .where(
            InvestigationCheckpoint.id == checkpoint_id,
            InvestigationCheckpoint.status == "resuming",
        )
        .values(status="failed")
    )

    if result.rowcount != 1:
        db.rollback()
        raise ValueError(
            "Checkpoint could not be marked as failed."
        )

    db.commit()
