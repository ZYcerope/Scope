from __future__ import annotations

import math
import warnings
from dataclasses import dataclass
from io import BytesIO

from PIL import Image, ImageOps, UnidentifiedImageError

from scope_backend.compute import (
    blood_engine,
    exposure_report,
    native_engine,
    vision_metrics,
)
from scope_backend.domain.observation import ANALYSIS_VERSION
from scope_backend.services.fingerprint import create_perceptual_hash
from scope_backend.services.quality import QualityAssessment, QualityPolicy


class ImageInspectionError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class ImageInspection:
    width: int
    height: int
    image_format: str
    brightness_mean: float
    contrast_stddev: float
    edge_strength_mean: float
    quality_signals: tuple[str, ...]
    quality_gate: str
    quality_score: float
    sharpness_laplacian: float
    edge_density: float
    colorfulness: float
    saturation_mean: float
    local_contrast: float
    exposure_balance: float
    gradient_p95: float
    tenengrad_mean: float
    luminance_entropy: float
    shadow_clip_ratio: float
    highlight_clip_ratio: float
    dynamic_range: float
    perceptual_hash: str
    analysis_version: str
    cv_engine: str
    assessment: QualityAssessment


def _sniff_image_format(content: bytes) -> str | None:
    if content.startswith(b"\xff\xd8\xff"):
        return "JPEG"
    if content.startswith(b"\x89PNG\r\n\x1a\n"):
        return "PNG"
    if len(content) >= 12 and content[:4] == b"RIFF" and content[8:12] == b"WEBP":
        return "WEBP"
    return None


class ImageInspector:
    allowed_formats = frozenset({"JPEG", "PNG", "WEBP"})

    def __init__(
        self,
        max_pixels: int,
        minimum_edge: int,
        analysis_max_edge: int = 1024,
        quality_policy: QualityPolicy | None = None,
    ) -> None:
        if max_pixels < 1 or minimum_edge < 1 or analysis_max_edge < 64:
            raise ValueError("Image inspection limits must be positive and non-trivial.")
        self.max_pixels = max_pixels
        self.minimum_edge = minimum_edge
        self.analysis_max_edge = analysis_max_edge
        self.quality_policy = quality_policy or QualityPolicy()

    def inspect(self, content: bytes) -> ImageInspection:
        if not content:
            raise ImageInspectionError("The uploaded file is empty.")

        sniffed_format = _sniff_image_format(content)
        if sniffed_format is None:
            raise ImageInspectionError("Only JPEG, PNG, and WebP images are accepted.")

        try:
            with warnings.catch_warnings():
                warnings.simplefilter("error", Image.DecompressionBombWarning)
                with Image.open(BytesIO(content)) as source:
                    image_format = source.format
                    source_width, source_height = source.size
                    frame_count = getattr(source, "n_frames", 1)
                    if image_format not in self.allowed_formats or image_format != sniffed_format:
                        raise ImageInspectionError(
                            "Only JPEG, PNG, and WebP images are accepted."
                        )
                    if frame_count != 1:
                        raise ImageInspectionError(
                            "Animated and multi-frame images are not accepted."
                        )
                    if source_width <= 0 or source_height <= 0:
                        raise ImageInspectionError("The image dimensions are invalid.")
                    if source_width * source_height > self.max_pixels:
                        raise ImageInspectionError(
                            "The image exceeds the configured pixel limit."
                        )
                    source.verify()

                with Image.open(BytesIO(content)) as source:
                    source.load()
                    normalized = ImageOps.exif_transpose(source).convert("RGB")
                    try:
                        normalized.thumbnail(
                            (self.analysis_max_edge, self.analysis_max_edge),
                            Image.Resampling.LANCZOS,
                        )
                        width, height = normalized.size
                        rgb_bytes = normalized.tobytes()
                        metrics = vision_metrics(rgb_bytes, width, height)
                        exposure = exposure_report(rgb_bytes)

                        grayscale = normalized.convert("L")
                        try:
                            small = grayscale.resize((9, 8), Image.Resampling.LANCZOS)
                            try:
                                perceptual_hash = create_perceptual_hash(small.tobytes())
                            finally:
                                small.close()
                        finally:
                            grayscale.close()
                    finally:
                        normalized.close()
        except ImageInspectionError:
            raise
        except (
            UnidentifiedImageError,
            OSError,
            SyntaxError,
            ValueError,
            Image.DecompressionBombError,
            Image.DecompressionBombWarning,
        ) as exc:
            raise ImageInspectionError("The file is not a safe, readable image.") from exc

        brightness_mean = round(metrics.luminance_mean, 3)
        contrast_stddev = round(math.sqrt(max(metrics.luminance_variance, 0.0)), 3)
        sharpness_laplacian = round(metrics.laplacian_variance, 3)
        assessment = self.quality_policy.assess(
            width=width,
            height=height,
            brightness_mean=brightness_mean,
            contrast_stddev=contrast_stddev,
            sharpness_laplacian=sharpness_laplacian,
            gradient_mean=metrics.gradient_mean,
            shadow_clip_ratio=exposure.shadow_clip_ratio,
            highlight_clip_ratio=exposure.highlight_clip_ratio,
            exposure_balance=metrics.exposure_balance,
            minimum_edge=self.minimum_edge,
        )

        return ImageInspection(
            width=width,
            height=height,
            image_format=image_format or "UNKNOWN",
            brightness_mean=brightness_mean,
            contrast_stddev=contrast_stddev,
            edge_strength_mean=round(metrics.gradient_mean, 3),
            quality_signals=tuple(signal.value for signal in assessment.signals),
            quality_gate=assessment.gate.value,
            quality_score=assessment.score,
            sharpness_laplacian=sharpness_laplacian,
            edge_density=round(metrics.edge_density, 5),
            colorfulness=round(metrics.colorfulness, 3),
            saturation_mean=round(metrics.saturation_mean, 4),
            local_contrast=round(metrics.local_contrast, 3),
            exposure_balance=round(metrics.exposure_balance, 4),
            gradient_p95=round(metrics.gradient_p95, 3),
            tenengrad_mean=round(metrics.tenengrad_mean, 3),
            luminance_entropy=round(exposure.entropy_bits, 4),
            shadow_clip_ratio=round(exposure.shadow_clip_ratio, 5),
            highlight_clip_ratio=round(exposure.highlight_clip_ratio, 5),
            dynamic_range=round(exposure.dynamic_range, 4),
            perceptual_hash=perceptual_hash,
            analysis_version=ANALYSIS_VERSION,
            cv_engine=f"{native_engine()}+{blood_engine()}",
            assessment=assessment,
        )
