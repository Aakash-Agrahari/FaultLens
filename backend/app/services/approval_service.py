import hashlib
import json
import uuid

from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.approval_request import ApprovalRequest


DEFAULT_APPROVAL_TTL_HOURS = 24


def _arguments_hash(arguments: dict) -> str:
    canonical = json.dumps(
        arguments,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )

    return hashlib.sha256(
        canonical.encode("utf-8")
    ).hexdigest()


def create_approval_request(
    db: Session,
    incident_id: uuid.UUID,
    tool_call_id: str,
    tool_name: str,
    arguments: dict,
    ttl_hours: int = DEFAULT_APPROVAL_TTL_HOURS,
    checkpoint_id: uuid.UUID | None = None,
) -> ApprovalRequest:
    if not isinstance(arguments, dict):
        raise ValueError("Tool arguments must be a dictionary.")

    if not tool_call_id or not tool_call_id.strip():
        raise ValueError("Tool call ID cannot be empty.")

    if not tool_name or not tool_name.strip():
        raise ValueError("Tool name cannot be empty.")

    if (
        isinstance(ttl_hours, bool)
        or not isinstance(ttl_hours, int)
        or ttl_hours < 1
        or ttl_hours > 168
    ):
        raise ValueError(
            "Approval TTL must be between 1 and 168 hours."
        )

    request = ApprovalRequest(
        id=uuid.uuid4(),
        incident_id=incident_id,
        tool_call_id=tool_call_id,
        tool_name=tool_name,
        arguments=arguments,
        arguments_hash=_arguments_hash(arguments),
        status="pending",
        expires_at=(
            datetime.now(timezone.utc)
            + timedelta(hours=ttl_hours)
        ),
        checkpoint_id=checkpoint_id,
    )

    db.add(request)
    db.commit()
    db.refresh(request)

    return request


def get_approval_request(
    db: Session,
    approval_id: uuid.UUID,
) -> ApprovalRequest | None:
    return db.get(ApprovalRequest, approval_id)


def list_pending_approvals(
    db: Session,
    incident_id: uuid.UUID | None = None,
) -> list[ApprovalRequest]:
    now = datetime.now(timezone.utc)

    statement = (
        select(ApprovalRequest)
        .where(ApprovalRequest.status == "pending")
        .where(ApprovalRequest.expires_at > now)
        .order_by(ApprovalRequest.created_at.desc())
    )

    if incident_id is not None:
        statement = statement.where(
            ApprovalRequest.incident_id == incident_id
        )

    return list(db.scalars(statement).all())


def decide_approval_request(
    db: Session,
    approval_id: uuid.UUID,
    approved: bool,
    reason: str | None = None,
) -> ApprovalRequest:
    if not isinstance(approved, bool):
        raise ValueError("Approval decision must be a boolean.")

    if reason is not None and not isinstance(reason, str):
        raise ValueError("Decision reason must be a string.")

    if reason is not None and len(reason) > 2000:
        raise ValueError(
            "Decision reason cannot exceed 2000 characters."
        )

    statement = (
        select(ApprovalRequest)
        .where(ApprovalRequest.id == approval_id)
        .with_for_update()
    )

    request = db.scalar(statement)

    if request is None:
        raise ValueError("Approval request not found.")

    if request.status != "pending":
        raise ValueError(
            f"Approval request is already {request.status}."
        )

    now = datetime.now(timezone.utc)

    if request.expires_at <= now:
        request.status = "expired"
        request.decided_at = now
        db.commit()
        db.refresh(request)

        raise ValueError("Approval request has expired.")

    request.status = "approved" if approved else "rejected"
    request.decision_reason = reason
    request.decided_at = now

    db.commit()
    db.refresh(request)

    return request
