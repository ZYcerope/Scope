from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
from typing import Any

from scope_backend.config import get_settings


@dataclass(frozen=True, slots=True)
class ModelStatus:
    state: str
    reason: str
    model_name: str | None = None
    model_version: str | None = None


class ModelRegistry:
    maximum_artifact_bytes = 2_000_000_000

    def __init__(self, manifest_path: str | None = None) -> None:
        self.manifest_path = (
            manifest_path
            if manifest_path is not None
            else get_settings().model_manifest_path
        )

    def status(self) -> ModelStatus:
        if not self.manifest_path:
            return ModelStatus("disabled", "No model manifest is configured.")

        manifest_file = Path(self.manifest_path)
        if not manifest_file.is_file():
            return ModelStatus("disabled", "The configured model manifest does not exist.")

        try:
            manifest: Any = json.loads(manifest_file.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return ModelStatus("disabled", "The model manifest cannot be read.")
        if not isinstance(manifest, dict):
            return ModelStatus("disabled", "The model manifest must be a JSON object.")

        artifact_value = manifest.get("artifact_path")
        expected_digest = manifest.get("artifact_sha256")
        if not isinstance(artifact_value, str) or not isinstance(expected_digest, str):
            return ModelStatus("disabled", "The manifest is missing artifact integrity fields.")

        relative_artifact = Path(artifact_value)
        if relative_artifact.is_absolute():
            return ModelStatus("disabled", "Absolute model artifact paths are not accepted.")

        artifact_root = manifest_file.parent.resolve()
        artifact_path = (artifact_root / relative_artifact).resolve()
        if artifact_root not in artifact_path.parents:
            return ModelStatus(
                "disabled",
                "The model artifact path escapes its configured directory.",
            )
        if not artifact_path.is_file():
            return ModelStatus("disabled", "The model artifact is unavailable.")
        if artifact_path.stat().st_size > self.maximum_artifact_bytes:
            return ModelStatus("disabled", "The model artifact exceeds the configured size limit.")

        digest = hashlib.sha256()
        try:
            with artifact_path.open("rb") as artifact:
                for chunk in iter(lambda: artifact.read(1024 * 1024), b""):
                    digest.update(chunk)
        except OSError:
            return ModelStatus("disabled", "The model artifact could not be read.")

        if digest.hexdigest() != expected_digest:
            return ModelStatus("disabled", "The model artifact digest does not match its manifest.")

        model_name = manifest.get("model_name")
        model_version = manifest.get("model_version")
        if manifest.get("validation_status") != "externally_validated":
            return ModelStatus(
                "research_only",
                "The model has no recorded external validation approval.",
                model_name if isinstance(model_name, str) else None,
                model_version if isinstance(model_version, str) else None,
            )

        if manifest.get("intended_use") != "clinician_supervised_research":
            return ModelStatus(
                "disabled",
                "The model intended-use declaration is not permitted.",
                model_name if isinstance(model_name, str) else None,
                model_version if isinstance(model_version, str) else None,
            )

        return ModelStatus(
            "review_required",
            "Artifact checks passed; independent governance approval is still required.",
            model_name if isinstance(model_name, str) else None,
            model_version if isinstance(model_version, str) else None,
        )
