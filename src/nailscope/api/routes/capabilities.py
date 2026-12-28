from fastapi import APIRouter

from nailscope.ml.registry import ModelRegistry

router = APIRouter(tags=["capabilities"])


@router.get("/capabilities")
async def capabilities() -> dict[str, object]:
    model_status = ModelRegistry().status()
    return {
        "image_integrity_checks": True,
        "observation_history": True,
        "raw_image_retention": False,
        "disease_diagnosis": False,
        "treatment_recommendations": False,
        "model_inference": model_status.state,
        "model_reason": model_status.reason,
        "clinical_validation_required": True,
    }
