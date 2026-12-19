from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision = "b8d4e2f19a60"
down_revision = "7c91e2a4b6d0"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "investigation_checkpoints",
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
            "snapshot",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
        ),
        sa.Column(
            "status",
            sa.String(length=30),
            nullable=False,
            server_default="awaiting_approval",
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.CheckConstraint(
            "status IN ('awaiting_approval', 'resumed', 'failed', 'expired')",
            name="ck_investigation_checkpoints_status",
        ),
    )

    op.create_index(
        "ix_investigation_checkpoints_incident_id",
        "investigation_checkpoints",
        ["incident_id"],
    )

    op.add_column(
        "approval_requests",
        sa.Column(
            "checkpoint_id",
            postgresql.UUID(as_uuid=True),
            nullable=True,
        ),
    )

    op.create_foreign_key(
        "fk_approval_requests_checkpoint_id",
        "approval_requests",
        "investigation_checkpoints",
        ["checkpoint_id"],
        ["id"],
        ondelete="SET NULL",
    )

    op.create_index(
        "ix_approval_requests_checkpoint_id",
        "approval_requests",
        ["checkpoint_id"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_approval_requests_checkpoint_id",
        table_name="approval_requests",
    )

    op.drop_constraint(
        "fk_approval_requests_checkpoint_id",
        "approval_requests",
        type_="foreignkey",
    )

    op.drop_column("approval_requests", "checkpoint_id")

    op.drop_index(
        "ix_investigation_checkpoints_incident_id",
        table_name="investigation_checkpoints",
    )

    op.drop_table("investigation_checkpoints")