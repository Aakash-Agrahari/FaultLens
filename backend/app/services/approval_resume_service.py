from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.tools.tool_calling_loop import ToolCallingLoop, ToolCallingResult
from app.models.approval_request import ApprovalRequest
from app.models.investigation_checkpoint import InvestigationCheckpoint
from app.services.approval_service import _arguments_hash
from app.services.checkpoint_service import (
    claim_pending_checkpoint,
    create_investigation_checkpoint,
    mark_checkpoint_failed,
    mark_checkpoint_resumed,
    restore_tool_calling_result,
)
from app.services.approval_service import create_approval_request


def resume_approved_investigation(
    db: Session,
    checkpoint_id: uuid.UUID,
    tool_loop: ToolCallingLoop,
) -> ToolCallingResult:
    """
    Resume a paused investigation after validating all approval decisions.

    Approval decisions authorize the corresponding tool calls. They do not
    directly execute remediation outside the tool-calling loop.
    """

    if not isinstance(checkpoint_id, uuid.UUID):
        raise ValueError("A valid checkpoint_id is required.")

    checkpoint = db.get(InvestigationCheckpoint, checkpoint_id)

    if checkpoint is None:
        raise ValueError("Checkpoint not found.")

    if checkpoint.status != "awaiting_approval":
        raise ValueError(
            f"Checkpoint cannot be resumed because its status is "
            f"'{checkpoint.status}'."
        )

    system_prompt, user_prompt, previous_result = (
        restore_tool_calling_result(checkpoint)
    )

    if previous_result.stop_reason != "approval_required":
        raise ValueError("Checkpoint does not contain a pending approval.")

    pending_calls = {
        call.id: call
        for call in previous_result.pending_tool_calls
    }

    required_approval_ids = set(
        previous_result.pending_approval_tool_calls
    )

    if not required_approval_ids:
        raise ValueError("Checkpoint has no pending approval decisions.")

    if not required_approval_ids.issubset(pending_calls):
        raise ValueError("Checkpoint contains inconsistent pending tool calls.")

    approval_rows = db.scalars(
        select(ApprovalRequest).where(
            ApprovalRequest.checkpoint_id == checkpoint_id
        )
    ).all()

    approvals_by_call_id = {
        approval.tool_call_id: approval
        for approval in approval_rows
    }

    if set(approvals_by_call_id) != required_approval_ids:
        raise ValueError(
            "Approval records do not match the checkpoint's pending calls."
        )

    approval_decisions: dict[str, bool] = {}

    for call_id in required_approval_ids:
        approval = approvals_by_call_id[call_id]
        call = pending_calls[call_id]

        if approval.tool_name != call.name:
            raise ValueError("Approval tool name does not match the checkpoint.")

        if approval.arguments_hash != _arguments_hash(call.arguments):
            raise ValueError(
                "Approval arguments do not match the checkpoint."
            )

        if approval.status == "pending":
            raise ValueError("All approval requests must be decided first.")

        if approval.status not in {"approved", "rejected"}:
            raise ValueError(
                f"Approval request has invalid status '{approval.status}'."
            )

        approval_decisions[call_id] = approval.status == "approved"

    # Atomically claim the checkpoint. Only one concurrent request can win.
    claimed_checkpoint = claim_pending_checkpoint(db, checkpoint_id)

    if claimed_checkpoint is None:
        raise ValueError("Checkpoint not found.")

    try:
        result = await_tool_loop_resume(
            tool_loop=tool_loop,
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            previous_result=previous_result,
            approval_decisions=approval_decisions,
        )

        if not isinstance(result, ToolCallingResult):
            raise TypeError("Tool loop returned an invalid result.")

        if result.stop_reason == "approval_required":
            # A further tool call needs approval. Save a new checkpoint
            # rather than losing the newly paused investigation.
            new_checkpoint = create_investigation_checkpoint(
                db=db,
                incident_id=claimed_checkpoint.incident_id,
                result=result,
                system_prompt=system_prompt,
                user_prompt=user_prompt,
            )

            for call_id in result.pending_approval_tool_calls:
                call = next(
                    (
                        item
                        for item in result.pending_tool_calls
                        if item.id == call_id
                    ),
                    None,
                )

                if call is None:
                    raise ValueError(
                        "A pending approval references an unknown tool call."
                    )

                create_approval_request(
                    db=db,
                    incident_id=claimed_checkpoint.incident_id,
                    checkpoint_id=new_checkpoint.id,
                    tool_call_id=call.id,
                    tool_name=call.name,
                    arguments=call.arguments,
                )

        mark_checkpoint_resumed(db, checkpoint_id)

        return result

    except Exception:
        mark_checkpoint_failed(db, checkpoint_id)
        raise


def await_tool_loop_resume(
    tool_loop: ToolCallingLoop,
    system_prompt: str,
    user_prompt: str,
    previous_result: ToolCallingResult,
    approval_decisions: dict[str, bool],
) -> ToolCallingResult:
    """
    Run the async tool loop from this synchronous service.
    """

    import asyncio

    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(
            tool_loop.resume(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                previous_result=previous_result,
                approval_decisions=approval_decisions,
            )
        )

    raise RuntimeError(
        "This synchronous service cannot run inside an active event loop."
    )