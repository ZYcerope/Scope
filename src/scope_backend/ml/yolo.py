from __future__ import annotations

import importlib
import importlib.util
import threading
from dataclasses import dataclass
from operator import attrgetter
from pathlib import Path
from typing import Any

from PIL import Image

DetectionDict = dict[str, float | int | str | list[float]]

_INFERENCE_LOCK = threading.Lock()
_MODEL_LOAD_LOCK = threading.Lock()
_DETECTOR_CACHE: dict[tuple[str, float, int, str | None, int], YoloDetector] = {}
_IMAGE_SUFFIXES = frozenset({".pt", ".onnx", ".engine", ".torchscript", ".mlpackage", ".tflite"})


class DetectionUnavailableError(RuntimeError):
    pass


@dataclass(frozen=True, slots=True)
class DetectionStatus:
    state: str
    reason: str
    model: str


@dataclass(frozen=True, slots=True)
class Detection:
    class_id: int
    class_name: str
    confidence: float
    bbox: tuple[float, float, float, float]

    def as_dict(self) -> DetectionDict:
        return {
            "class_id": self.class_id,
            "class_name": self.class_name,
            "confidence": round(self.confidence, 4),
            "bbox": [round(value, 6) for value in self.bbox],
        }


def _create_model(model_path: str) -> Any:
    module = importlib.import_module("ultralytics")
    model_class: Any = attrgetter("YOLO")(module)
    return model_class(model_path)


def _model_path_is_available(model_path: str) -> bool:
    path = Path(model_path)
    if path.is_absolute() or "/" in model_path or "\\" in model_path:
        return path.is_file()
    return path.suffix.lower() in _IMAGE_SUFFIXES


class YoloDetector:
    def __init__(
        self,
        *,
        model_path: str,
        confidence: float = 0.25,
        image_size: int = 640,
        device: str | None = None,
        max_detections: int = 100,
    ) -> None:
        if not model_path:
            raise ValueError("A YOLO model path is required.")
        if not 0.0 <= confidence <= 1.0:
            raise ValueError("The YOLO confidence threshold must be between 0 and 1.")
        if image_size < 32 or image_size > 4096:
            raise ValueError("The YOLO image size must be between 32 and 4096.")
        if max_detections < 1 or max_detections > 1000:
            raise ValueError("The YOLO maximum detection count must be between 1 and 1000.")
        self.model_path = model_path
        self.confidence = confidence
        self.image_size = image_size
        self.device = device
        self.max_detections = max_detections
        self._model: Any | None = None
        self._load_failure: str | None = None

    def status(self) -> DetectionStatus:
        if importlib.util.find_spec("ultralytics") is None:
            return DetectionStatus(
                "unavailable",
                "Ultralytics is not installed in this environment.",
                self.model_path,
            )
        if not _model_path_is_available(self.model_path):
            return DetectionStatus(
                "unavailable",
                "The configured YOLO model file does not exist.",
                self.model_path,
            )
        if self._load_failure is not None:
            return DetectionStatus("unavailable", self._load_failure, self.model_path)
        return DetectionStatus("ready", "YOLO detector is available.", self.model_path)

    def _ensure_model(self) -> Any:
        cached = self._model
        if cached is not None:
            return cached
        with _MODEL_LOAD_LOCK:
            loaded = self._model
            if loaded is None:
                try:
                    loaded = _create_model(self.model_path)
                except Exception as exc:
                    self._load_failure = "The YOLO model could not be loaded."
                    raise DetectionUnavailableError(self._load_failure) from exc
                self._model = loaded
                self._load_failure = None
            return loaded

    def detect(self, image: Image.Image) -> tuple[Detection, ...]:
        model = self._ensure_model()
        options: dict[str, Any] = {
            "source": image,
            "conf": self.confidence,
            "imgsz": self.image_size,
            "max_det": self.max_detections,
            "verbose": False,
        }
        if self.device:
            options["device"] = self.device
        try:
            with _INFERENCE_LOCK:
                results = model.predict(**options)
        except DetectionUnavailableError:
            raise
        except Exception as exc:
            raise DetectionUnavailableError(
                "The YOLO model could not process this image."
            ) from exc

        if not results:
            return ()
        result = results[0]
        boxes = getattr(result, "boxes", None)
        if boxes is None:
            return ()
        coordinates = boxes.xyxy.cpu().tolist()
        confidences = boxes.conf.cpu().tolist()
        classes = boxes.cls.cpu().tolist()
        names = getattr(result, "names", {})
        shape = getattr(result, "orig_shape", None)
        if shape is None:
            width, height = image.size
        else:
            height, width = int(shape[0]), int(shape[1])
        if width <= 0 or height <= 0:
            return ()

        detections: list[Detection] = []
        for coordinate, score, raw_class in zip(
            coordinates, confidences, classes, strict=False
        ):
            class_id = int(raw_class)
            if isinstance(names, dict):
                class_name = str(names.get(class_id, class_id))
            else:
                class_name = str(names[class_id]) if class_id < len(names) else str(class_id)
            x_min, y_min, x_max, y_max = (float(value) for value in coordinate)
            normalized = (
                min(max(x_min / width, 0.0), 1.0),
                min(max(y_min / height, 0.0), 1.0),
                min(max(x_max / width, 0.0), 1.0),
                min(max(y_max / height, 0.0), 1.0),
            )
            detections.append(
                Detection(
                    class_id=class_id,
                    class_name=class_name,
                    confidence=min(max(float(score), 0.0), 1.0),
                    bbox=normalized,
                )
            )
        detections.sort(key=lambda item: item.confidence, reverse=True)
        return tuple(detections[: self.max_detections])


def get_yolo_detector(
    *,
    model_path: str,
    confidence: float,
    image_size: int,
    device: str | None,
    max_detections: int,
) -> YoloDetector:
    key = (model_path, confidence, image_size, device, max_detections)
    with _MODEL_LOAD_LOCK:
        detector = _DETECTOR_CACHE.get(key)
        if detector is None:
            detector = YoloDetector(
                model_path=model_path,
                confidence=confidence,
                image_size=image_size,
                device=device,
                max_detections=max_detections,
            )
            _DETECTOR_CACHE[key] = detector
        return detector


def clear_detector_cache() -> None:
    with _MODEL_LOAD_LOCK:
        _DETECTOR_CACHE.clear()
