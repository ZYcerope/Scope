import hashlib
import json

from scope_backend.ml.registry import ModelRegistry


def test_registry_rejects_missing_manifest(tmp_path) -> None:
    status = ModelRegistry(str(tmp_path / "missing.json")).status()
    assert status.state == "disabled"


def test_registry_requires_external_validation(tmp_path) -> None:
    artifact = tmp_path / "weights.bin"
    artifact.write_bytes(b"synthetic-model-artifact")
    manifest = tmp_path / "manifest.json"
    manifest.write_text(
        json.dumps(
            {
                "model_name": "synthetic",
                "model_version": "0.0.1",
                "artifact_path": "weights.bin",
                "artifact_sha256": hashlib.sha256(artifact.read_bytes()).hexdigest(),
                "validation_status": "research_only",
                "intended_use": "clinician_supervised_research",
            }
        ),
        encoding="utf-8",
    )
    status = ModelRegistry(str(manifest)).status()
    assert status.state == "research_only"


def test_registry_rejects_path_traversal(tmp_path) -> None:
    outside = tmp_path.parent / "outside.bin"
    outside.write_bytes(b"synthetic")
    manifest = tmp_path / "manifest.json"
    manifest.write_text(
        json.dumps(
            {
                "artifact_path": "../outside.bin",
                "artifact_sha256": hashlib.sha256(outside.read_bytes()).hexdigest(),
            }
        ),
        encoding="utf-8",
    )
    status = ModelRegistry(str(manifest)).status()
    assert status.state == "disabled"
    assert "escapes" in status.reason
