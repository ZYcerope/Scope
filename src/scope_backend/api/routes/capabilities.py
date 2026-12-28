from typing import Annotated

from fastapi import APIRouter, Depends

from scope_backend.api.schemas import CapabilitiesResponse
from scope_backend.compute import (
    native_capabilities,
    native_engine,
)
from scope_backend.config import Settings, get_settings
from scope_backend.domain.observation import ANALYSIS_VERSION
from scope_backend.ml.registry import ModelRegistry
from scope_backend.ml.yolo import DetectionStatus, get_yolo_detector

router = APIRouter(tags=["capabilities"])


def _detection_status(settings: Settings) -> DetectionStatus:
    if not settings.yolo_enabled:
        return DetectionStatus(
            "disabled",
            "YOLO detection is disabled by configuration.",
            settings.yolo_model_path,
        )
    return get_yolo_detector(
        model_path=settings.yolo_model_path,
        confidence=settings.yolo_confidence,
        image_size=settings.yolo_image_size,
        device=settings.yolo_device,
        max_detections=settings.yolo_max_detections,
    ).status()


@router.get("/capabilities", response_model=CapabilitiesResponse)
async def capabilities(
    settings: Annotated[Settings, Depends(get_settings)],
) -> CapabilitiesResponse:
    model_status = ModelRegistry(settings.model_manifest_path).status()
    detection = _detection_status(settings)
    capabilities = native_capabilities()
    return CapabilitiesResponse(
        image_integrity_checks=True,
        technical_quality_metrics=True,
        computer_vision_pipeline=True,
        perceptual_fingerprint=True,
        observation_history=True,
        site_specific_timeline=True,
        raw_image_retention=False,
        disease_diagnosis=False,
        treatment_recommendations=False,
        native_compute=native_engine(),
        native_capabilities=list(capabilities),
        detection_enabled=settings.yolo_enabled,
        detection_engine="yolo26",
        detection_model=detection.model,
        detection_status=detection.state,
        detection_reason=detection.reason,
        extended_cv_metrics="extended_metrics" in capabilities,
        perceptual_hash_kernel="perceptual_hash" in capabilities,
        rate_limiting=settings.rate_limit_enabled,
        analysis_version=ANALYSIS_VERSION,
        model_inference=model_status.state,
        model_reason=model_status.reason,
        clinical_validation_required=True,
    )
