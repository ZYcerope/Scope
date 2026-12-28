from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from nailscope.infrastructure.models import ObservationRecord


class ObservationRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(
        self,
        subject_id: str,
        image_fingerprint: str,
        image_format: str,
        image_width: int,
        image_height: int,
        quality_gate: str,
        consent_version: str,
    ) -> ObservationRecord:
        record = ObservationRecord(
            subject_id=subject_id,
            image_fingerprint=image_fingerprint,
            image_format=image_format,
            image_width=image_width,
            image_height=image_height,
            quality_gate=quality_gate,
            consent_version=consent_version,
        )
        self.session.add(record)
        await self.session.commit()
        await self.session.refresh(record)
        return record

    async def list_for_subject(
        self,
        subject_id: str,
        limit: int,
        offset: int,
    ) -> list[ObservationRecord]:
        statement = (
            select(ObservationRecord)
            .where(ObservationRecord.subject_id == subject_id)
            .order_by(ObservationRecord.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        result = await self.session.scalars(statement)
        return list(result.all())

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
