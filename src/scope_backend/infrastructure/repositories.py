from __future__ import annotations

from uuid import UUID, uuid4

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from scope_backend.infrastructure.models import AuditRecord, ObservationRecord


class ObservationRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(
        self,
        subject_id: str,
        request_id: str,
        site_code: str,
        image_fingerprint: str,
        image_format: str,
        image_width: int,
        image_height: int,
        brightness_mean: float,
        contrast_stddev: float,
        edge_strength_mean: float,
        quality_signals: list[str],
        quality_gate: str,
        consent_version: str,
        quality_score: float,
        sharpness_laplacian: float,
        edge_density: float,
        colorfulness: float,
        luminance_entropy: float,
        shadow_clip_ratio: float,
        highlight_clip_ratio: float,
        perceptual_hash: str,
        analysis_version: str,
        advanced_metrics: dict[str, float | int | str],
        detections: list[dict[str, float | int | str | list[float]]],
    ) -> ObservationRecord:
        record = ObservationRecord(
            id=uuid4(),
            subject_id=subject_id,
            site_code=site_code,
            image_fingerprint=image_fingerprint,
            image_format=image_format,
            image_width=image_width,
            image_height=image_height,
            brightness_mean=brightness_mean,
            contrast_stddev=contrast_stddev,
            edge_strength_mean=edge_strength_mean,
            quality_signals=quality_signals,
            quality_gate=quality_gate,
            consent_version=consent_version,
            quality_score=quality_score,
            sharpness_laplacian=sharpness_laplacian,
            edge_density=edge_density,
            colorfulness=colorfulness,
            luminance_entropy=luminance_entropy,
            shadow_clip_ratio=shadow_clip_ratio,
            highlight_clip_ratio=highlight_clip_ratio,
            perceptual_hash=perceptual_hash,
            analysis_version=analysis_version,
            advanced_metrics=advanced_metrics,
            detections=detections,
        )
        audit = AuditRecord(
            subject_id=subject_id,
            request_id=request_id,
            event_type="observation.created",
            observation_id=record.id,
        )
        self.session.add_all([record, audit])
        await self.session.commit()
        await self.session.refresh(record)
        return record

    async def list_for_subject(
        self,
        subject_id: str,
        site_code: str | None,
        limit: int,
        offset: int,
    ) -> list[ObservationRecord]:
        statement = select(ObservationRecord).where(
            ObservationRecord.subject_id == subject_id,
        )
        if site_code is not None:
            statement = statement.where(ObservationRecord.site_code == site_code)
        statement = (
            statement
            .order_by(desc(ObservationRecord.created_at))
            .limit(limit)
            .offset(offset)
        )
        result = await self.session.scalars(statement)
        return list(result.all())

    async def timeline_for_subject(
        self,
        subject_id: str,
        site_code: str,
        limit: int,
    ) -> list[ObservationRecord]:
        statement = (
            select(ObservationRecord)
            .where(
                ObservationRecord.subject_id == subject_id,
                ObservationRecord.site_code == site_code,
            )
            .order_by(desc(ObservationRecord.created_at))
            .limit(limit)
        )
        result = await self.session.scalars(statement)
        records = list(result.all())
        records.reverse()
        return records

    async def get_for_subject(
        self,
        observation_id: UUID,
        subject_id: str,
    ) -> ObservationRecord | None:
        statement = select(ObservationRecord).where(
            ObservationRecord.id == observation_id,
            ObservationRecord.subject_id == subject_id,
        )
        return await self.session.scalar(statement)
