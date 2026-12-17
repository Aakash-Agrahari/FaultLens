import hmac
import os

from fastapi import Header, HTTPException, status


def require_approval_token(
    approval_token: str | None = Header(
        default=None,
        alias="X-Approval-Token",
    ),
) -> None:
    configured_token = os.getenv("FAULTLENS_APPROVAL_TOKEN")

    if not configured_token:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Approval API token is not configured.",
        )

    if not approval_token or not hmac.compare_digest(
        approval_token,
        configured_token,
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing approval token.",
        )
