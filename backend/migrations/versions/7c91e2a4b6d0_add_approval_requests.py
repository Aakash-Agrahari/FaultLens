
"""add approval requests

Revision ID: 7c91e2a4b6d0
Revises: 5760a8d48d7d
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision = "7c91e2a4b6d0"
down_revision = "5760a8d48d7d"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "approval_requests",

        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
        ),

        sa.Column(
            "incident_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
        ),

        sa.Column(
            "tool_call_id",
            sa.String(length=255),
            nullable=False,
        ),

        sa.Column(
            "tool_name",
            sa.String(length=150),
            nullable=False,
        ),

        sa.Column(
            "arguments",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
        ),

        sa.Column(
            "arguments_hash",
            sa.String(length=64),
            nullable=False,
        ),

        sa.Column(
            "status",
            sa.String(length=20),
            server_default="pending",
            nullable=False,
        ),

        sa.Column(
            "decision_reason",
            sa.Text(),
            nullable=True,
        ),

        sa.Column(
            "expires_at",
            sa.DateTime(timezone=True),
            nullable=False,
        ),

        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),

        sa.Column(
            "decided_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),

        sa.CheckConstraint(
            "status IN ('pending', 'approved', 'rejected', 'expired')",
            name="ck_approval_requests_status",
        ),

        sa.ForeignKeyConstraint(
            ["incident_id"],
            ["incidents.id"],
            ondelete="CASCADE",
        ),

        sa.PrimaryKeyConstraint("id"),
    )

    op.create_index(
        "ix_approval_requests_incident_id",
        "approval_requests",
        ["incident_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        "ix_approval_requests_incident_id",
        table_name="approval_requests",
    )

    op.drop_table("approval_requests")
