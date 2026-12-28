from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class ExposureReport:
    shadow_clip_ratio: float
    highlight_clip_ratio: float
    entropy_bits: float
    median_luminance: float
    p05_luminance: float
    p95_luminance: float

    @property
    def dynamic_range(self) -> float:
        return max(self.p95_luminance - self.p05_luminance, 0.0)


@dataclass(frozen=True, slots=True)
class ToneReport:
    mean: float
    stddev: float
    skewness: float
    kurtosis: float
    minimum: float
    maximum: float
    p10: float
    p25: float
    p75: float
    p90: float


@dataclass(frozen=True, slots=True)
class ColorReport:
    saturation_mean: float
    saturation_stddev: float
    red_green_mean: float
    red_green_variance: float
    yellow_blue_mean: float
    yellow_blue_variance: float
    colorfulness: float
    chromatic_ratio: float


@dataclass(frozen=True, slots=True)
class HistogramReport:
    bins: tuple[float, ...]
    mean: float
    stddev: float
    entropy_bits: float
    dominant_bin: int


@dataclass(frozen=True, slots=True)
class ContrastReport:
    red_mean: float
    green_mean: float
    blue_mean: float
    red_stddev: float
    green_stddev: float
    blue_stddev: float
    red_shadow_ratio: float
    green_shadow_ratio: float
    blue_shadow_ratio: float
    red_highlight_ratio: float
    green_highlight_ratio: float
    blue_highlight_ratio: float
    shadow_clip_ratio: float
    highlight_clip_ratio: float


@dataclass(frozen=True, slots=True)
class QuadrantReport:
    quadrants: tuple[float, float, float, float]
    balance: float
    vertical_imbalance: float
    horizontal_imbalance: float


@dataclass(frozen=True, slots=True)
class FocusReport:
    gradient_mean: float
    tenengrad_mean: float
    laplacian_variance: float
    edge_density: float
    strong_edge_density: float
    laplacian_mean_abs: float


@dataclass(frozen=True, slots=True)
class NoiseReport:
    residual_mean_abs: float
    residual_stddev: float
    noise_sigma: float
    quiet_ratio: float
    busy_ratio: float


@dataclass(frozen=True, slots=True)
class OrientationReport:
    bins: tuple[float, ...]
    dominant_bin: int


@dataclass(frozen=True, slots=True)
class UniformityReport:
    block_mean: float
    block_stddev: float
    block_range: float
    flat_block_ratio: float
    busy_block_ratio: float
    block_count: int


@dataclass(frozen=True, slots=True)
class GridReport:
    cells: tuple[float, ...]


@dataclass(frozen=True, slots=True)
class SpecialistReport:
    exposure: ExposureReport
    tone: ToneReport
    color: ColorReport
    histogram: HistogramReport
    contrast: ContrastReport
    quadrant: QuadrantReport
    focus: FocusReport
    noise: NoiseReport
    orientation: OrientationReport
    uniformity: UniformityReport
    grid: GridReport
