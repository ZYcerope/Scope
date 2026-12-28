from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from scope_backend.domain.observation import NailSite

UnitInterval = Annotated[float, Field(ge=0.0, le=1.0)]


class DetectionResponse(BaseModel):
    class_id: int = Field(ge=0)
    class_name: str = Field(min_length=1, max_length=128)
    confidence: float = Field(ge=0.0, le=1.0)
    bbox: list[UnitInterval] = Field(min_length=4, max_length=4)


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
    sharpness_laplacian: float = Field(ge=0)
    edge_density: float = Field(ge=0, le=1)
    colorfulness: float = Field(ge=0)
    luminance_entropy: float = Field(ge=0, le=8)
    shadow_clip_ratio: float = Field(ge=0, le=1)
    highlight_clip_ratio: float = Field(ge=0, le=1)
    quality_score: float = Field(ge=0, le=100)
    perceptual_hash: str = Field(max_length=16, pattern=r"^[0-9a-f]*$")
    analysis_version: str = Field(min_length=1, max_length=16)
    quality_signals: list[str]
    quality_gate: Literal["basic_checks_passed", "recapture_recommended"]
    detections: list[DetectionResponse] = Field(default_factory=list)


class TimelineResponse(ObservationResponse):
    brightness_delta: float | None = None
    contrast_delta: float | None = None
    perceptual_distance: int | None = Field(default=None, ge=0, le=64)


class CapabilitiesResponse(BaseModel):
    image_integrity_checks: bool
    technical_quality_metrics: bool
    computer_vision_pipeline: bool
    perceptual_fingerprint: bool
    observation_history: bool
    site_specific_timeline: bool
    raw_image_retention: bool
    disease_diagnosis: bool
    treatment_recommendations: bool
    native_compute: str
    native_capabilities: list[str]
    detection_enabled: bool
    detection_engine: str
    detection_model: str
    detection_status: str
    detection_reason: str
    rate_limiting: bool
    analysis_version: str
    model_inference: str
    model_reason: str
    clinical_validation_required: bool
