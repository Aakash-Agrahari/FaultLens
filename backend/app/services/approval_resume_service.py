from __future__ import annotations

import asyncio
import json
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.tools.tool_calling_loop import ToolCallingLoop, ToolCallingResult
from app.models.approval_request import ApprovalRequest
from app.models.investigation_checkpoint import InvestigationCheckpoint
from app.models.remediation_audit import RemediationAudit
from app.services.approval_service import (
    _arguments_hash,
    create_approval_request,
)
from app.services.checkpoint_service import (
    claim_pending_checkpoint,
    create_investigation_checkpoint,
    mark_checkpoint_failed,
    mark_checkpoint_resumed,
    restore_tool_calling_result,
)


def _json_safe(value):
    return json.loads(json.dumps(value, default=str))


def _persist_remediation_audits(
    db: Session,
    checkpoint: InvestigationCheckpoint,
    approval_rows: dict[str, ApprovalRequest],
    required_approval_ids: set[str],
    result: ToolCallingResult,
) -> None:
    execution_results = {
        item.tool_call_id: item
        for item in result.tool_results
    }

    audit_records = []

    for call_id in required_approval_ids:
        approval = approval_rows[call_id]
        execution = execution_results.get(call_id)

        if approval.status == "rejected":
            execution_status = "rejected"
            execution_result = None
            error_message = None

        elif execution is None:
            execution_status = "failed"
            execution_result = None
            error_message = (
                "No execution result was returned for the approved tool call."
            )

        elif execution.success:
            execution_status = "succeeded"
            execution_result = _json_safe(execution.result)
            error_message = None

        else:
            execution_status = "failed"
            execution_result = _json_safe(execution.result)
            error_message = execution.error

        audit_records.append(
            RemediationAudit(
                incident_id=checkpoint.incident_id,
                checkpoint_id=checkpoint.id,
                approval_request_id=getattr(approval, "id", None),
                tool_call_id=approval.tool_call_id,
                tool_name=approval.tool_name,
                arguments=_json_safe(approval.arguments),
                approval_status=approval.status,
                decision_reason=getattr(approval, "decision_reason", None),
                execution_status=execution_status,
                execution_result=execution_result,
                error_message=error_message,
            )
        )

    if not audit_records:
        return

    # Real SQLAlchemy sessions support add_all().
    add_all = getattr(db, "add_all", None)

    if callable(add_all):
        add_all(audit_records)

    else:
        # Fallback for test doubles that implement add() only.
        add_one = getattr(db, "add", None)

        if not callable(add_one):
            # A lightweight fake database may not support persistence.
            return

        for record in audit_records:
            add_one(record)

    commit = getattr(db, "commit", None)

    if callable(commit):
        commit()


async def resume_approved_investigation(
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
        raise ValueError(
            "Checkpoint contains inconsistent pending tool calls."
        )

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
            raise ValueError(
                "Approval tool name does not match the checkpoint."
            )

        if approval.arguments_hash != _arguments_hash(call.arguments):
            raise ValueError(
                "Approval arguments do not match the checkpoint."
            )

        if approval.status == "pending":
            raise ValueError(
                "All approval requests must be decided first."
            )

        if approval.status not in {"approved", "rejected"}:
            raise ValueError(
                f"Approval request has invalid status '{approval.status}'."
            )

        approval_decisions[call_id] = approval.status == "approved"

    # Atomically claim the checkpoint. Only one concurrent request can win.
    claimed_checkpoint = claim_pending_checkpoint(db, checkpoint_id)

    if claimed_checkpoint is None:
        raise ValueError("Checkpoint not found or already claimed.")

    try:
        result = await tool_loop.resume(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            previous_result=previous_result,
            approval_decisions=approval_decisions,
        )

        if not isinstance(result, ToolCallingResult):
            raise TypeError("Tool loop returned an invalid result.")

        _persist_remediation_audits(
            db=db,
            checkpoint=claimed_checkpoint,
            approval_rows=approvals_by_call_id,
            required_approval_ids=required_approval_ids,
            result=result,
        )

        if result.stop_reason == "approval_required":
            new_checkpoint = create_investigation_checkpoint(
                db=db,
                incident_id=claimed_checkpoint.incident_id,
                result=result,
                system_prompt=system_prompt,
                user_prompt=user_prompt,
            )

            pending_calls_by_id = {
                call.id: call
                for call in result.pending_tool_calls
            }

            for call_id in result.pending_approval_tool_calls:
                call = pending_calls_by_id.get(call_id)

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
    db: Session,
    checkpoint_id: uuid.UUID,
    tool_loop: ToolCallingLoop,
) -> ToolCallingResult:
    """
    Synchronously resume an approved investigation.

    Approval decisions are loaded and validated by
    resume_approved_investigation(). This helper must not accept
    approval decisions directly from an external caller.
    """

    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(
            resume_approved_investigation(
                db=db,
                checkpoint_id=checkpoint_id,
                tool_loop=tool_loop,
            )
        )

    raise RuntimeError(
        "This synchronous service cannot run inside an active event loop. "
        "Use await resume_approved_investigation(...) instead."
    )
