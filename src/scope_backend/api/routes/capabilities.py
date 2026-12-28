from typing import Annotated

from fastapi import APIRouter, Depends

from scope_backend.api.schemas import CapabilitiesResponse
from scope_backend.compute import (
    BLOOD_KERNELS,
    blood_engine,
    blood_runtime_info,
    native_capabilities,
    native_engine,
)
from scope_backend.config import Settings, get_settings
from scope_backend.domain.observation import ANALYSIS_VERSION
from scope_backend.ml.registry import ModelRegistry

router = APIRouter(tags=["capabilities"])


@router.get("/capabilities", response_model=CapabilitiesResponse)
async def capabilities(
    settings: Annotated[Settings, Depends(get_settings)],
) -> CapabilitiesResponse:
    model_status = ModelRegistry(settings.model_manifest_path).status()
    runtime = blood_runtime_info()
    kernel_count = len(BLOOD_KERNELS) if runtime is None else runtime.kernel_count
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
        exposure_kernel=blood_engine(),
        native_capabilities=list(capabilities),
        blood_kernel_count=kernel_count,
        extended_cv_metrics="extended_metrics" in capabilities,
        perceptual_hash_kernel="perceptual_hash" in capabilities,
        rate_limiting=settings.rate_limit_enabled,
        analysis_version=ANALYSIS_VERSION,
        model_inference=model_status.state,
        model_reason=model_status.reason,
        clinical_validation_required=True,
    )
