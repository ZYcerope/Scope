from __future__ import annotations

from dataclasses import dataclass

from scope_backend.domain.observation import QualityGate, QualitySignal


@dataclass(frozen=True, slots=True)
class QualityAssessment:
    signals: tuple[QualitySignal, ...]
    gate: QualityGate
    score: float


@dataclass(frozen=True, slots=True)
class QualityPolicy:
    minimum_contrast: float = 12.0
    minimum_sharpness: float = 20.0
    minimum_texture: float = 1.5
    maximum_shadow_clip_ratio: float = 0.35
    maximum_highlight_clip_ratio: float = 0.10
    minimum_exposure_balance: float = 0.75
    minimum_brightness: float = 25.0
    maximum_brightness: float = 230.0

    def assess(
        self,
        *,
        width: int,
        height: int,
        brightness_mean: float,
        contrast_stddev: float,
        sharpness_laplacian: float,
        gradient_mean: float,
        shadow_clip_ratio: float,
        highlight_clip_ratio: float,
        exposure_balance: float,
        minimum_edge: int,
    ) -> QualityAssessment:
        signals: list[QualitySignal] = []
        if min(width, height) < minimum_edge:
            signals.append(QualitySignal.LOW_RESOLUTION)
        if brightness_mean < self.minimum_brightness:
            signals.append(QualitySignal.UNDEREXPOSED)
        if brightness_mean > self.maximum_brightness:
            signals.append(QualitySignal.OVEREXPOSED)
        if contrast_stddev < self.minimum_contrast:
            signals.append(QualitySignal.LOW_CONTRAST)
        if sharpness_laplacian < self.minimum_sharpness:
            signals.append(QualitySignal.BLURRY)
        if gradient_mean < self.minimum_texture:
            signals.append(QualitySignal.FLAT_TEXTURE)
        if shadow_clip_ratio > self.maximum_shadow_clip_ratio:
            signals.append(QualitySignal.SHADOW_CLIPPING)
        if highlight_clip_ratio > self.maximum_highlight_clip_ratio:
            signals.append(QualitySignal.HIGHLIGHT_CLIPPING)
        if exposure_balance < self.minimum_exposure_balance:
            signals.append(QualitySignal.UNEVEN_ILLUMINATION)

        penalties = {
            QualitySignal.LOW_RESOLUTION: 20.0,
            QualitySignal.UNDEREXPOSED: 20.0,
            QualitySignal.OVEREXPOSED: 20.0,
            QualitySignal.LOW_CONTRAST: 15.0,
            QualitySignal.BLURRY: 15.0,
            QualitySignal.FLAT_TEXTURE: 10.0,
            QualitySignal.SHADOW_CLIPPING: 10.0,
            QualitySignal.HIGHLIGHT_CLIPPING: 10.0,
            QualitySignal.UNEVEN_ILLUMINATION: 10.0,
        }
        score = max(0.0, 100.0 - sum(penalties[signal] for signal in signals))
        gate = QualityGate.RECAPTURE_RECOMMENDED if signals else QualityGate.BASIC_CHECKS_PASSED
        return QualityAssessment(signals=tuple(signals), gate=gate, score=round(score, 2))
