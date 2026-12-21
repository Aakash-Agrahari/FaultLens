from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision = "d4e8f7a1c902"
down_revision = "c91f6a2d4e80"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "remediation_audits",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            nullable=False,
        ),
        sa.Column(
            "incident_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("incidents.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "checkpoint_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey(
                "investigation_checkpoints.id",
                ondelete="SET NULL",
            ),
            nullable=True,
        ),
        sa.Column(
            "approval_request_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("approval_requests.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("tool_call_id", sa.String(255), nullable=False),
        sa.Column("tool_name", sa.String(150), nullable=False),
        sa.Column("arguments", postgresql.JSONB(), nullable=False),
        sa.Column("approval_status", sa.String(20), nullable=False),
        sa.Column("decision_reason", sa.Text(), nullable=True),
        sa.Column("execution_status", sa.String(20), nullable=False),
        sa.Column("execution_result", postgresql.JSONB(), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column(
            "executed_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.CheckConstraint(
            "approval_status IN ('approved', 'rejected')",
            name="ck_remediation_audits_approval_status",
        ),
        sa.CheckConstraint(
            "execution_status IN ('succeeded', 'failed', 'rejected')",
            name="ck_remediation_audits_execution_status",
        ),
    )

    op.create_index(
        "ix_remediation_audits_incident_id",
        "remediation_audits",
        ["incident_id"],
    )

    op.create_index(
        "ix_remediation_audits_checkpoint_id",
        "remediation_audits",
        ["checkpoint_id"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_remediation_audits_checkpoint_id",
        table_name="remediation_audits",
    )

    op.drop_index(
        "ix_remediation_audits_incident_id",
        table_name="remediation_audits",
    )

    op.drop_table("remediation_audits")