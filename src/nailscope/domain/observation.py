from dataclasses import dataclass
from typing import Literal
from uuid import UUID


QualityGate = Literal["basic_checks_passed", "recapture_recommended"]


@dataclass(frozen=True, slots=True)
class Observation:
    id: UUID
    subject_id: str
    image_fingerprint: str
    image_format: str
    image_width: int
    image_height: int
    quality_gate: QualityGate
    consent_version: str
