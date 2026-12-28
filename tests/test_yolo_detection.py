from __future__ import annotations

from io import BytesIO
from typing import Any

import pytest
from PIL import Image

from scope_backend.ml import yolo
from scope_backend.ml.yolo import (
    DetectionUnavailableError,
    YoloDetector,
    clear_detector_cache,
    get_yolo_detector,
)
from scope_backend.services.image_inspection import ImageInspector


class _FakeValues:
    def __init__(self, values: list[Any]) -> None:
        self._values = values

    def cpu(self) -> _FakeValues:
        return self

    def tolist(self) -> list[Any]:
        return self._values


class _FakeBoxes:
    def __init__(
        self,
        xyxy: list[list[float]],
        confidence: list[float],
        classes: list[float],
    ) -> None:
        self.xyxy = _FakeValues(xyxy)
        self.conf = _FakeValues(confidence)
        self.cls = _FakeValues(classes)


class _FakeResult:
    def __init__(self, boxes: _FakeBoxes, shape: tuple[int, int]) -> None:
        self.boxes = boxes
        self.names = {0: "nail", 1: "finger"}
        self.orig_shape = shape


class _FakeModel:
    def __init__(self, result: _FakeResult) -> None:
        self.result = result
        self.calls: list[dict[str, Any]] = []

    def predict(self, **kwargs: Any) -> list[_FakeResult]:
        self.calls.append(kwargs)
        return [self.result]


def _encode_png(size: tuple[int, int] = (64, 64)) -> bytes:
    output = BytesIO()
    Image.new("RGB", size, (120, 120, 120)).save(output, format="PNG")
    return output.getvalue()


def test_missing_local_model_reports_unavailable(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(
        "scope_backend.ml.yolo.importlib.util.find_spec",
        lambda name: object(),
    )
    detector = YoloDetector(model_path=str(tmp_path / "missing-yolo26.pt"))
    status = detector.status()
    assert status.state == "unavailable"
    assert "does not exist" in status.reason


def test_plain_official_model_name_is_ready(monkeypatch) -> None:
    monkeypatch.setattr(
        "scope_backend.ml.yolo.importlib.util.find_spec",
        lambda name: object(),
    )
    status = YoloDetector(model_path="yolo26n.pt").status()
    assert status.state == "ready"


def test_detector_normalizes_and_sorts_predictions(monkeypatch) -> None:
    boxes = _FakeBoxes(
        xyxy=[[10.0, 20.0, 110.0, 120.0], [0.0, 0.0, 50.0, 50.0]],
        confidence=[0.6, 0.9],
        classes=[1.0, 0.0],
    )
    fake_model = _FakeModel(_FakeResult(boxes, (200, 100)))
    monkeypatch.setattr(yolo, "_create_model", lambda path: fake_model)
    detector = YoloDetector(
        model_path="yolo26n.pt",
        confidence=0.3,
        image_size=512,
        max_detections=10,
    )
    image = Image.new("RGB", (100, 200), (10, 10, 10))
    detections = detector.detect(image)
    assert [item.class_name for item in detections] == ["nail", "finger"]
    assert detections[0].confidence == pytest.approx(0.9)
    assert detections[0].bbox == pytest.approx((0.0, 0.0, 0.5, 0.25))
    assert detections[1].bbox == pytest.approx((0.1, 0.1, 1.0, 0.6))
    assert fake_model.calls[0]["conf"] == 0.3
    assert fake_model.calls[0]["imgsz"] == 512


def test_detector_wraps_model_failure(monkeypatch) -> None:
    def fail(path: str) -> Any:
        raise RuntimeError("broken weights")

    monkeypatch.setattr(yolo, "_create_model", fail)
    detector = YoloDetector(model_path="yolo26n.pt")
    with pytest.raises(DetectionUnavailableError, match="could not be loaded"):
        detector.detect(Image.new("RGB", (32, 32)))


def test_detector_cache_reuses_instances() -> None:
    clear_detector_cache()
    first = get_yolo_detector(
        model_path="yolo26n.pt",
        confidence=0.25,
        image_size=640,
        device=None,
        max_detections=100,
    )
    second = get_yolo_detector(
        model_path="yolo26n.pt",
        confidence=0.25,
        image_size=640,
        device=None,
        max_detections=100,
    )
    assert first is second


def test_inspection_includes_detections(monkeypatch) -> None:
    boxes = _FakeBoxes(
        xyxy=[[8.0, 8.0, 40.0, 40.0]],
        confidence=[0.75],
        classes=[0.0],
    )
    fake_model = _FakeModel(_FakeResult(boxes, (64, 64)))
    monkeypatch.setattr(yolo, "_create_model", lambda path: fake_model)
    detector = YoloDetector(model_path="yolo26n.pt")
    inspection = ImageInspector(
        max_pixels=20_000,
        minimum_edge=32,
        detector=detector,
    ).inspect(_encode_png())
    assert len(inspection.detections) == 1
    assert inspection.detections[0].class_name == "nail"
    assert inspection.detections[0].confidence == pytest.approx(0.75)
    assert inspection.detection_model == "yolo26n.pt"
    assert inspection.advanced_metrics["detection_count"] == 1
    assert inspection.analysis_version == "cv-3"
