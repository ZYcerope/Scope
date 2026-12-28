import sqlalchemy as sa
from alembic import op

revision = "0002_scope_beta_features"
down_revision = "0001_create_observations"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "observations",
        sa.Column("site_code", sa.String(length=32), nullable=False, server_default="unspecified"),
    )
    op.add_column(
        "observations",
        sa.Column("brightness_mean", sa.Float(), nullable=False, server_default="0"),
    )
    op.add_column(
        "observations",
        sa.Column("contrast_stddev", sa.Float(), nullable=False, server_default="0"),
    )
    op.add_column(
        "observations",
        sa.Column("edge_strength_mean", sa.Float(), nullable=False, server_default="0"),
    )
    op.add_column(
        "observations",
        sa.Column("quality_signals", sa.JSON(), nullable=False, server_default=sa.text("'[]'")),
    )
    op.create_index(
        "ix_observations_subject_site_created",
        "observations",
        ["subject_id", "site_code", "created_at"],
        unique=False,
    )
    op.create_table(
        "audit_events",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("subject_id", sa.String(length=128), nullable=False),
        sa.Column("request_id", sa.String(length=64), nullable=False),
        sa.Column("event_type", sa.String(length=64), nullable=False),
        sa.Column("observation_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )
    op.create_index(
        "ix_audit_events_subject_created",
        "audit_events",
        ["subject_id", "created_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_audit_events_subject_created", table_name="audit_events")
    op.drop_table("audit_events")
    op.drop_index("ix_observations_subject_site_created", table_name="observations")
    op.drop_column("observations", "quality_signals")
    op.drop_column("observations", "edge_strength_mean")
    op.drop_column("observations", "contrast_stddev")
    op.drop_column("observations", "brightness_mean")
    op.drop_column("observations", "site_code")
