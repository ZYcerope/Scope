import sqlalchemy as sa
from alembic import op

revision = "0004_scope_yolo_detection"
down_revision = "0003_scope_alpha_vision"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "observations",
        sa.Column(
            "detections",
            sa.JSON(),
            nullable=False,
            server_default=sa.text("'[]'"),
        ),
    )


def downgrade() -> None:
    op.drop_column("observations", "detections")
