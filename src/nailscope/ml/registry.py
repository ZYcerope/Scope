from dataclasses import dataclass
import hashlib
import json
from pathlib import Path

from nailscope.config import get_settings


@dataclass(frozen=True, slots=True)
class ModelStatus:
    state: str
    reason: str
    model_name: str | None = None
    model_version: str | None = None


class ModelRegistry:
    def __init__(self, manifest_path: str | None = None) -> None:
        self.manifest_path = manifest_path or get_settings().model_manifest_path

    def status(self) -> ModelStatus:
        if not self.manifest_path:
            return ModelStatus("disabled", "No model manifest is configured.")

        manifest_file = Path(self.manifest_path)
        if not manifest_file.is_file():
            return ModelStatus("disabled", "The configured model manifest does not exist.")

        try:
            manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return ModelStatus("disabled", "The model manifest cannot be read.")

        artifact_value = manifest.get("artifact_path")
        expected_digest = manifest.get("artifact_sha256")
        if not isinstance(artifact_value, str) or not isinstance(expected_digest, str):
            return ModelStatus("disabled", "The manifest is missing artifact integrity fields.")

        artifact_path = Path(artifact_value)
        if not artifact_path.is_file():
            return ModelStatus("disabled", "The model artifact is unavailable.")

        actual_digest = hashlib.sha256(artifact_path.read_bytes()).hexdigest()
        if actual_digest != expected_digest:
            return ModelStatus("disabled", "The model artifact digest does not match its manifest.")

        if manifest.get("validation_status") != "externally_validated":
            return ModelStatus(
                "research_only",
                "The model has no recorded external validation approval.",
                manifest.get("model_name"),
                manifest.get("model_version"),
            )

        if manifest.get("intended_use") != "clinician_supervised_research":
            return ModelStatus("disabled", "The model intended-use declaration is not permitted.")

        return ModelStatus(
            "review_required",
            "Artifact checks passed; independent governance approval is still required.",
            manifest.get("model_name"),
            manifest.get("model_version"),
        )
