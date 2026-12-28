from typing import Annotated

from fastapi import APIRouter, Depends

from scope_backend.api.schemas import CapabilitiesResponse
from scope_backend.config import Settings, get_settings
from scope_backend.ml.registry import ModelRegistry

router = APIRouter(tags=["capabilities"])


@router.get("/capabilities", response_model=CapabilitiesResponse)
async def capabilities(
    settings: Annotated[Settings, Depends(get_settings)],
) -> CapabilitiesResponse:
    model_status = ModelRegistry(settings.model_manifest_path).status()
    return CapabilitiesResponse(
        image_integrity_checks=True,
        technical_quality_metrics=True,
        observation_history=True,
        site_specific_timeline=True,
        raw_image_retention=False,
        disease_diagnosis=False,
        treatment_recommendations=False,
        model_inference=model_status.state,
        model_reason=model_status.reason,
        clinical_validation_required=True,
    )
