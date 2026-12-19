import json
import uuid

from dataclasses import asdict, is_dataclass
from datetime import date, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.tools.tool_calling_loop import ToolCallingResult
from app.models.investigation_checkpoint import InvestigationCheckpoint
from types import SimpleNamespace

def _to_json_safe(value: Any) -> Any:
    """Convert supported values into JSON-compatible data."""

    if value is None or isinstance(value, (str, int, float, bool)):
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
            if not isinstance(key, (str, int, float, bool)):
                raise TypeError(
                    "Checkpoint dictionary keys must be JSON-compatible."
                )

            result[str(key)] = _to_json_safe(item)

        return result

    if isinstance(value, (list, tuple)):
        return [_to_json_safe(item) for item in value]

    raise TypeError(
        f"Unsupported checkpoint value: {type(value).__name__}"
    )


def create_investigation_checkpoint(
    db: Session,
    incident_id: uuid.UUID,
    result: ToolCallingResult,
    system_prompt: str,
    user_prompt: str,
) -> InvestigationCheckpoint:
    """Persist the state required to resume a paused tool investigation."""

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

    snapshot = {
        "system_prompt": system_prompt,
        "user_prompt": user_prompt,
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

    # Verify strict JSON serialization before writing to PostgreSQL.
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


def get_checkpoint(
    db: Session,
    checkpoint_id: uuid.UUID,
) -> InvestigationCheckpoint | None:
    return db.get(InvestigationCheckpoint, checkpoint_id)


def lock_pending_checkpoint(
    db: Session,
    checkpoint_id: uuid.UUID,
) -> InvestigationCheckpoint | None:
    """Load a checkpoint under a row lock for future resume handling."""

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