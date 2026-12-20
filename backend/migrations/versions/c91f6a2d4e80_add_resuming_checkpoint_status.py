from alembic import op

revision = "c91f6a2d4e80"
down_revision = "b8d4e2f19a60"
branch_labels = None
depends_on = None

def upgrade() -> None:
    op.drop_constraint(
        "ck_investigation_checkpoints_status",
        "investigation_checkpoints",
        type_="check",
    )

    op.create_check_constraint(
        "ck_investigation_checkpoints_status",
        "investigation_checkpoints",
        "status IN "
        "('awaiting_approval', 'resuming', 'resumed', 'failed', 'expired')",
    )
    

def downgrade() -> None:
    # Ensure no row violates the previous constraint.
    op.execute(
        """
        UPDATE investigation_checkpoints
        SET status = 'failed'
        WHERE status = 'resuming'
        """
    )

    op.drop_constraint(
        "ck_investigation_checkpoints_status",
        "investigation_checkpoints",
        type_="check",
    )

    op.create_check_constraint(
        "ck_investigation_checkpoints_status",
        "investigation_checkpoints",
        "status IN ('awaiting_approval', 'resumed', 'failed', 'expired')",
    )
