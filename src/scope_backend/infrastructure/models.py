from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import JSON, DateTime, Float, Index, Integer, String, Uuid, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class ObservationRecord(Base):
    __tablename__ = "observations"
    __table_args__ = (
        Index("ix_observations_subject_created", "subject_id", "created_at"),
        Index("ix_observations_subject_site_created", "subject_id", "site_code", "created_at"),
        Index("ix_observations_subject_perceptual_hash", "subject_id", "perceptual_hash"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    subject_id: Mapped[str] = mapped_column(String(128), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    image_fingerprint: Mapped[str] = mapped_column(String(64), nullable=False)
    image_format: Mapped[str] = mapped_column(String(8), nullable=False)
    image_width: Mapped[int] = mapped_column(Integer, nullable=False)
    image_height: Mapped[int] = mapped_column(Integer, nullable=False)
    site_code: Mapped[str] = mapped_column(String(32), nullable=False)
    brightness_mean: Mapped[float] = mapped_column(Float, nullable=False)
    contrast_stddev: Mapped[float] = mapped_column(Float, nullable=False)
    edge_strength_mean: Mapped[float] = mapped_column(Float, nullable=False)
    sharpness_laplacian: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    edge_density: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    colorfulness: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    luminance_entropy: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    shadow_clip_ratio: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    highlight_clip_ratio: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    quality_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    quality_signals: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    quality_gate: Mapped[str] = mapped_column(String(32), nullable=False)
    perceptual_hash: Mapped[str] = mapped_column(String(16), nullable=False, default="")
    analysis_version: Mapped[str] = mapped_column(String(16), nullable=False, default="cv-3")
    advanced_metrics: Mapped[dict[str, float | int | str]] = mapped_column(
        JSON, nullable=False, default=dict
    )
    detections: Mapped[list[dict[str, float | int | str | list[float]]]] = mapped_column(
        JSON, nullable=False, default=list
    )
    consent_version: Mapped[str] = mapped_column(String(64), nullable=False)


class AuditRecord(Base):
    __tablename__ = "audit_events"
    __table_args__ = (
        Index("ix_audit_events_subject_created", "subject_id", "created_at"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    subject_id: Mapped[str] = mapped_column(String(128), nullable=False)
    request_id: Mapped[str] = mapped_column(String(64), nullable=False)
    event_type: Mapped[str] = mapped_column(String(64), nullable=False)
    observation_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
