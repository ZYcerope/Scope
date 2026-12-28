import sqlalchemy as sa
from alembic import op

revision = "0001_create_observations"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "observations",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("subject_id", sa.String(length=128), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column("image_fingerprint", sa.String(length=64), nullable=False),
        sa.Column("image_format", sa.String(length=8), nullable=False),
        sa.Column("image_width", sa.Integer(), nullable=False),
        sa.Column("image_height", sa.Integer(), nullable=False),
        sa.Column("quality_gate", sa.String(length=32), nullable=False),
        sa.Column("consent_version", sa.String(length=64), nullable=False),
    )
    op.create_index(
        "ix_observations_subject_created",
        "observations",
        ["subject_id", "created_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_observations_subject_created", table_name="observations")
    op.drop_table("observations")
