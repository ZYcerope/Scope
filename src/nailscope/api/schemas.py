from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ObservationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    created_at: datetime
    image_format: str = Field(min_length=3, max_length=8)
    image_width: int = Field(gt=0)
    image_height: int = Field(gt=0)
    quality_gate: Literal["basic_checks_passed", "recapture_recommended"]
