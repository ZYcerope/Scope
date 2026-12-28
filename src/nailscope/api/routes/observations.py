from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from nailscope.api.schemas import ObservationResponse
from nailscope.config import Settings, get_settings
from nailscope.core.auth import Principal, get_current_principal
from nailscope.infrastructure.database import get_db_session
from nailscope.infrastructure.repositories import ObservationRepository
from nailscope.services.fingerprint import create_fingerprint
from nailscope.services.image_inspection import ImageInspectionError, ImageInspector

router = APIRouter(prefix="/observations", tags=["observations"])


@router.post("", response_model=ObservationResponse, status_code=status.HTTP_201_CREATED)
async def create_observation(
    file: Annotated[UploadFile, File()],
    consent_to_processing: Annotated[bool, Form()],
    consent_version: Annotated[str, Form(min_length=1, max_length=64)],
    principal: Annotated[Principal, Depends(get_current_principal)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> ObservationResponse:
    if not consent_to_processing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Explicit processing consent is required.",
        )

    content = await file.read(settings.upload_max_bytes + 1)
    await file.close()

    if len(content) > settings.upload_max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="The uploaded image exceeds the configured size limit.",
        )

    try:
        inspection = ImageInspector(
            max_pixels=settings.upload_max_pixels,
            minimum_edge=settings.min_image_edge,
        ).inspect(content)
    except ImageInspectionError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc

    fingerprint_key = settings.image_fingerprint_key.get_secret_value()
    if len(fingerprint_key) < 32:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Image fingerprinting is not configured.",
        )

    fingerprint = create_fingerprint(content, fingerprint_key)
    record = await ObservationRepository(session).create(
        subject_id=principal.subject,
        image_fingerprint=fingerprint,
        image_format=inspection.image_format,
        image_width=inspection.width,
        image_height=inspection.height,
        quality_gate=inspection.quality_gate,
        consent_version=consent_version,
    )
    return ObservationResponse.model_validate(record)


@router.get("", response_model=list[ObservationResponse])
async def list_observations(
    principal: Annotated[Principal, Depends(get_current_principal)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[ObservationResponse]:
    records = await ObservationRepository(session).list_for_subject(
        subject_id=principal.subject,
        limit=limit,
        offset=offset,
    )
    return [ObservationResponse.model_validate(record) for record in records]


@router.get("/{observation_id}", response_model=ObservationResponse)
async def get_observation(
    observation_id: UUID,
    principal: Annotated[Principal, Depends(get_current_principal)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> ObservationResponse:
    record = await ObservationRepository(session).get_for_subject(
        observation_id=observation_id,
        subject_id=principal.subject,
    )
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Observation was not found.",
        )
    return ObservationResponse.model_validate(record)
