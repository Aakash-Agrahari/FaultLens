import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.tools.investigation_tool_loop import (
    create_investigation_tool_loop,
)
from app.core.security import require_approval_token
from app.api.dependencies import get_current_user
from app.db.database import get_db
from app.models.approval_request import ApprovalRequest
from app.models.incident import Incident
from app.models.investigation_checkpoint import InvestigationCheckpoint
from app.models.user import User
from app.schemas.approval import (
    ApprovalDecisionRequest,
    ApprovalRequestResponse,
)
from app.services.approval_resume_service import (
    resume_approved_investigation,
)
from app.services.approval_service import (
    decide_approval_request,
)

router = APIRouter(
    prefix="/api/v1/approvals",
    tags=["Approvals"],
    dependencies=[Depends(require_approval_token)],
)


def get_owned_approval(
    db: Session,
    approval_id: uuid.UUID,
    user_id: uuid.UUID,
) -> ApprovalRequest:
    request = db.scalar(
        select(ApprovalRequest)
        .join(Incident, ApprovalRequest.incident_id == Incident.id)
        .where(
            ApprovalRequest.id == approval_id,
            Incident.user_id == user_id,
        )
    )

    if request is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Approval request not found.",
        )

    return request


def get_owned_checkpoint(
    db: Session,
    checkpoint_id: uuid.UUID,
    user_id: uuid.UUID,
) -> InvestigationCheckpoint:
    checkpoint = db.scalar(
        select(InvestigationCheckpoint)
        .join(
            Incident,
            InvestigationCheckpoint.incident_id == Incident.id,
        )
        .where(
            InvestigationCheckpoint.id == checkpoint_id,
            Incident.user_id == user_id,
        )
    )

    if checkpoint is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Checkpoint not found.",
        )

    return checkpoint


@router.get(
    "",
    response_model=list[ApprovalRequestResponse],
)
def get_pending_approvals(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    statement = (
        select(ApprovalRequest)
        .join(Incident, ApprovalRequest.incident_id == Incident.id)
        .where(
            Incident.user_id == current_user.id,
            ApprovalRequest.status == "pending",
        )
        .order_by(ApprovalRequest.created_at.desc())
    )

    return list(db.scalars(statement).all())


@router.get(
    "/{approval_id}",
    response_model=ApprovalRequestResponse,
)
def get_approval(
    approval_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return get_owned_approval(
        db,
        approval_id,
        current_user.id,
    )


@router.post(
    "/{approval_id}/approve",
    response_model=ApprovalRequestResponse,
)
def approve_request(
    approval_id: uuid.UUID,
    payload: ApprovalDecisionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    get_owned_approval(db, approval_id, current_user.id)

    try:
        return decide_approval_request(
            db=db,
            approval_id=approval_id,
            approved=True,
            reason=payload.reason,
        )
    except ValueError as exc:
        message = str(exc)
        code = (
            status.HTTP_404_NOT_FOUND
            if message == "Approval request not found."
            else status.HTTP_409_CONFLICT
        )
        raise HTTPException(
            status_code=code,
            detail=message,
        ) from exc


@router.post(
    "/{approval_id}/reject",
    response_model=ApprovalRequestResponse,
)
def reject_request(
    approval_id: uuid.UUID,
    payload: ApprovalDecisionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    get_owned_approval(db, approval_id, current_user.id)

    try:
        return decide_approval_request(
            db=db,
            approval_id=approval_id,
            approved=False,
            reason=payload.reason,
        )
    except ValueError as exc:
        message = str(exc)
        code = (
            status.HTTP_404_NOT_FOUND
            if message == "Approval request not found."
            else status.HTTP_409_CONFLICT
        )
        raise HTTPException(
            status_code=code,
            detail=message,
        ) from exc


@router.post(
    "/checkpoints/{checkpoint_id}/resume",
)
async def resume_approved_checkpoint(
    checkpoint_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    get_owned_checkpoint(db, checkpoint_id, current_user.id)

    try:
        tool_loop = await create_investigation_tool_loop()

        result = await resume_approved_investigation(
            db=db,
            checkpoint_id=checkpoint_id,
            tool_loop=tool_loop,
        )

        return {
            "checkpoint_id": str(checkpoint_id),
            "status": result.stop_reason,
            "iterations": result.iterations,
            "error": result.error,
        }

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc

    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(exc),
        ) from exc