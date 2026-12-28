import sqlalchemy as sa
from alembic import op

revision = "0003_scope_alpha_vision"
down_revision = "0002_scope_beta_features"
branch_labels = None
depends_on = None

_COLUMNS = (
    ("sharpness_laplacian", sa.Float(), "0"),
    ("edge_density", sa.Float(), "0"),
    ("colorfulness", sa.Float(), "0"),
    ("luminance_entropy", sa.Float(), "0"),
    ("shadow_clip_ratio", sa.Float(), "0"),
    ("highlight_clip_ratio", sa.Float(), "0"),
    ("quality_score", sa.Float(), "0"),
    ("perceptual_hash", sa.String(length=16), ""),
    ("analysis_version", sa.String(length=16), "cv-1"),
)


def upgrade() -> None:
    for name, column_type, default in _COLUMNS:
        op.add_column(
            "observations",
            sa.Column(name, column_type, nullable=False, server_default=default),
        )
    op.add_column(
        "observations",
        sa.Column(
            "advanced_metrics",
            sa.JSON(),
            nullable=False,
            server_default=sa.text("'{}'"),
        ),
    )
    op.create_index(
        "ix_observations_subject_perceptual_hash",
        "observations",
        ["subject_id", "perceptual_hash"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_observations_subject_perceptual_hash", table_name="observations")
    op.drop_column("observations", "advanced_metrics")
    for name, _, _ in reversed(_COLUMNS):
        op.drop_column("observations", name)
