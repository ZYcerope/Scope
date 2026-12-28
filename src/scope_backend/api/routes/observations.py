from __future__ import annotations

import asyncio
from typing import Annotated
from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    Query,
    Request,
    UploadFile,
    status,
)
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from scope_backend.api.schemas import ObservationResponse, TimelineResponse
from scope_backend.config import Settings, get_settings
from scope_backend.core.auth import Principal, get_current_principal
from scope_backend.domain.observation import NailSite
from scope_backend.infrastructure.database import get_db_session
from scope_backend.infrastructure.models import ObservationRecord
from scope_backend.infrastructure.repositories import ObservationRepository
from scope_backend.ml.yolo import (
    DetectionUnavailableError,
    YoloDetector,
    get_yolo_detector,
)
from scope_backend.services.fingerprint import create_fingerprint, perceptual_distance
from scope_backend.services.image_inspection import ImageInspectionError, ImageInspector

router = APIRouter(prefix="/observations", tags=["observations"])

_MULTIPART_OVERHEAD_BYTES = 262_144


def _inspection_semaphore(request: Request, settings: Settings) -> asyncio.Semaphore:
    slots: asyncio.Semaphore | None = getattr(request.app.state, "inspection_slots", None)
    if slots is None:
        slots = asyncio.Semaphore(settings.inspection_concurrency_limit)
        request.app.state.inspection_slots = slots
    return slots


def _yolo_detector(settings: Settings) -> YoloDetector | None:
    if not settings.yolo_enabled:
        return None
    return get_yolo_detector(
        model_path=settings.yolo_model_path,
        confidence=settings.yolo_confidence,
        image_size=settings.yolo_image_size,
        device=settings.yolo_device,
        max_detections=settings.yolo_max_detections,
    )


def _require_fingerprint_key(settings: Settings) -> str:
    key = settings.image_fingerprint_key.get_secret_value()
    if len(key) < 32:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Image fingerprinting is not configured.",
        )
    return key


def _validate_declared_length(request: Request, settings: Settings) -> None:
    content_length = request.headers.get("content-length")
    if content_length is None:
        return
    try:
        declared_length = int(content_length)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The content-length header is invalid.",
        ) from exc
    if declared_length < 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The content-length header is invalid.",
        )
    if declared_length > settings.upload_max_bytes + _MULTIPART_OVERHEAD_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="The request exceeds the configured upload limit.",
        )


async def _read_upload(file: UploadFile, settings: Settings) -> bytes:
    try:
        content = await file.read(settings.upload_max_bytes + 1)
    finally:
        await file.close()
    if len(content) > settings.upload_max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="The uploaded image exceeds the configured size limit.",
        )
    return content


@router.post("", response_model=ObservationResponse, status_code=status.HTTP_201_CREATED)
async def create_observation(
    request: Request,
    file: Annotated[UploadFile, File()],
    site_code: Annotated[NailSite, Form()],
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

    fingerprint_key = _require_fingerprint_key(settings)
    _validate_declared_length(request, settings)
    content = await _read_upload(file, settings)

    semaphore = _inspection_semaphore(request, settings)
    async with semaphore:
        try:
            inspection = await run_in_threadpool(
                ImageInspector(
                    max_pixels=settings.upload_max_pixels,
                    minimum_edge=settings.min_image_edge,
                    analysis_max_edge=settings.vision_analysis_max_edge,
                    detector=_yolo_detector(settings),
                ).inspect,
                content,
            )
        except DetectionUnavailableError as exc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=str(exc),
            ) from exc
        except ImageInspectionError as exc:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=str(exc),
            ) from exc

    fingerprint = create_fingerprint(content, fingerprint_key)
    record = await ObservationRepository(session).create(
        subject_id=principal.subject,
        request_id=request.state.request_id,
        site_code=site_code.value,
        image_fingerprint=fingerprint,
        image_format=inspection.image_format,
        image_width=inspection.width,
        image_height=inspection.height,
        brightness_mean=inspection.brightness_mean,
        contrast_stddev=inspection.contrast_stddev,
        edge_strength_mean=inspection.edge_strength_mean,
        quality_signals=list(inspection.quality_signals),
        quality_gate=inspection.quality_gate,
        consent_version=consent_version,
        quality_score=inspection.quality_score,
        sharpness_laplacian=inspection.sharpness_laplacian,
        edge_density=inspection.edge_density,
        colorfulness=inspection.colorfulness,
        luminance_entropy=inspection.luminance_entropy,
        shadow_clip_ratio=inspection.shadow_clip_ratio,
        highlight_clip_ratio=inspection.highlight_clip_ratio,
        perceptual_hash=inspection.perceptual_hash,
        analysis_version=inspection.analysis_version,
        advanced_metrics=dict(inspection.advanced_metrics),
        detections=[detection.as_dict() for detection in inspection.detections],
    )
    return ObservationResponse.model_validate(record)


@router.get("/timeline", response_model=list[TimelineResponse])
async def observation_timeline(
    principal: Annotated[Principal, Depends(get_current_principal)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    site_code: Annotated[NailSite, Query()],
    limit: Annotated[int, Query(ge=2, le=100)] = 50,
) -> list[TimelineResponse]:
    records = await ObservationRepository(session).timeline_for_subject(
        subject_id=principal.subject,
        site_code=site_code.value,
        limit=limit,
    )
    timeline: list[TimelineResponse] = []
    previous: ObservationRecord | None = None
    for record in records:
        point = TimelineResponse.model_validate(record)
        if previous is not None:
            updates: dict[str, float | int] = {
                "brightness_delta": round(record.brightness_mean - previous.brightness_mean, 3),
                "contrast_delta": round(record.contrast_stddev - previous.contrast_stddev, 3),
            }
            if len(record.perceptual_hash) == 16 and len(previous.perceptual_hash) == 16:
                try:
                    updates["perceptual_distance"] = perceptual_distance(
                        record.perceptual_hash, previous.perceptual_hash
                    )
                except ValueError:
                    updates["perceptual_distance"] = 0
            point = point.model_copy(update=updates)
        timeline.append(point)
        previous = record
    return timeline


@router.get("", response_model=list[ObservationResponse])
async def list_observations(
    principal: Annotated[Principal, Depends(get_current_principal)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    site_code: Annotated[NailSite | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[ObservationResponse]:
    records = await ObservationRepository(session).list_for_subject(
        subject_id=principal.subject,
        site_code=site_code.value if site_code else None,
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
