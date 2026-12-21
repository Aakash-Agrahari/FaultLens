import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.database import Base


class RemediationAudit(Base):
    __tablename__ = "remediation_audits"

    __table_args__ = (
        CheckConstraint(
            "approval_status IN ('approved', 'rejected')",
            name="ck_remediation_audits_approval_status",
        ),
        CheckConstraint(
            "execution_status IN ('succeeded', 'failed', 'rejected')",
            name="ck_remediation_audits_execution_status",
        ),
        Index("ix_remediation_audits_incident_id", "incident_id"),
        Index("ix_remediation_audits_checkpoint_id", "checkpoint_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    incident_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("incidents.id", ondelete="CASCADE"),
        nullable=False,
    )

    checkpoint_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("investigation_checkpoints.id", ondelete="SET NULL"),
        nullable=True,
    )

    approval_request_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("approval_requests.id", ondelete="SET NULL"),
        nullable=True,
    )

    tool_call_id: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    tool_name: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
    )

    arguments: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
    )

    approval_status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )

    decision_reason: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    execution_status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )

    execution_result: Mapped[Any | None] = mapped_column(
        JSONB,
        nullable=True,
    )

    error_message: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    executed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )