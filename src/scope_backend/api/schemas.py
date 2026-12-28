from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from scope_backend.domain.observation import NailSite


class ObservationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    created_at: datetime
    site_code: NailSite
    image_format: str = Field(min_length=3, max_length=8)
    image_width: int = Field(gt=0)
    image_height: int = Field(gt=0)
    brightness_mean: float = Field(ge=0, le=255)
    contrast_stddev: float = Field(ge=0, le=128)
    edge_strength_mean: float = Field(ge=0, le=255)
    quality_signals: list[str]
    quality_gate: Literal["basic_checks_passed", "recapture_recommended"]


class TimelineResponse(ObservationResponse):
    brightness_delta: float | None = None
    contrast_delta: float | None = None


class CapabilitiesResponse(BaseModel):
    image_integrity_checks: bool
    technical_quality_metrics: bool
    observation_history: bool
    site_specific_timeline: bool
    raw_image_retention: bool
    disease_diagnosis: bool
    treatment_recommendations: bool
    model_inference: str
    model_reason: str
    blood_kernel: str
    clinical_validation_required: bool
