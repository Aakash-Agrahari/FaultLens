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

        if message == "Approval request not found.":
            code = status.HTTP_404_NOT_FOUND
        else:
            code = status.HTTP_409_CONFLICT

        raise HTTPException(
            status_code=code,
            detail=message,
        )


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

        if message == "Approval request not found.":
            code = status.HTTP_404_NOT_FOUND
        else:
            code = status.HTTP_409_CONFLICT

        raise HTTPException(
            status_code=code,
            detail=message,
        )
