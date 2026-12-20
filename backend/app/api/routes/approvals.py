import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.core.security import require_approval_token
from app.schemas.approval import (
    ApprovalDecisionRequest,
    ApprovalRequestResponse,
)
from app.services.approval_service import (
    decide_approval_request,
    get_approval_request,
    list_pending_approvals,
)
from app.services.approval_resume_service import (
    resume_approved_investigation,
)
from app.ai.tools.investigation_tool_loop import (
    create_investigation_tool_loop,
)


router = APIRouter(
    prefix="/api/v1/approvals",
    tags=["Approvals"],
    dependencies=[Depends(require_approval_token)],
)


@router.get(
    "",
    response_model=list[ApprovalRequestResponse],
)
def get_pending_approvals(
    db: Session = Depends(get_db),
):
    return list_pending_approvals(db)


@router.get(
    "/{approval_id}",
    response_model=ApprovalRequestResponse,
)
def get_approval(
    approval_id: uuid.UUID,
    db: Session = Depends(get_db),
):
    request = get_approval_request(db, approval_id)

    if request is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Approval request not found.",
        )

    return request


@router.post(
    "/{approval_id}/approve",
    response_model=ApprovalRequestResponse,
)
def approve_request(
    approval_id: uuid.UUID,
    payload: ApprovalDecisionRequest,
    db: Session = Depends(get_db),
):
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
):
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
):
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
