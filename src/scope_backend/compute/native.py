from __future__ import annotations

import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass

_VisionTuple = tuple[
    float,
    float,
    float,
    float,
    float,
    float,
    float,
    float,
    float,
    float,
    float,
    float,
    float,
]
_RustStatistics = Callable[[bytes], tuple[float, float]]
_RustVision = Callable[[bytes, int, int], _VisionTuple]
_GRADIENT_BUCKET_WIDTH = 2.0
_GRADIENT_BUCKET_COUNT = 1024
_EDGE_MAGNITUDE_THRESHOLD = 32.0
_LOCAL_CONTRAST_BLOCK = 8

_RustExtended = Callable[[bytes, int, int], tuple[list[float], str, str]]
_RustHistogram = Callable[
    [bytes, int, int], tuple[float, float, float, float, float, float]
]
_RustHash = Callable[[bytes, int, int], str]
_RustHamming = Callable[[str, str], int]

_rust_luminance_statistics: _RustStatistics | None
_rust_vision_metrics: _RustVision | None
_rust_extended_metrics: _RustExtended | None
_rust_histogram_summary: _RustHistogram | None
_rust_perceptual_hash: _RustHash | None
_rust_hamming_distance: _RustHamming | None

try:
    from scope_compute import (
        extended_metrics as _rust_extended_metrics,
        hamming_distance as _rust_hamming_distance,
        histogram_summary as _rust_histogram_summary,
        luminance_statistics as _rust_luminance_statistics,
        perceptual_hash as _rust_perceptual_hash,
        vision_metrics as _rust_vision_metrics,
    )
except (ImportError, OSError):
    _rust_luminance_statistics = None
    _rust_vision_metrics = None
    _rust_extended_metrics = None
    _rust_histogram_summary = None
    _rust_perceptual_hash = None
    _rust_hamming_distance = None


@dataclass(frozen=True, slots=True)
class VisionMetrics:
    luminance_mean: float
    luminance_variance: float
    gradient_mean: float
    gradient_p95: float
    tenengrad_mean: float
    laplacian_variance: float
    edge_density: float
    colorfulness: float
    saturation_mean: float
    local_contrast: float
    exposure_balance: float
    horizontal_gradient_mean: float
    vertical_gradient_mean: float


def native_engine() -> str:
    return "rust" if _rust_vision_metrics is not None else "python_fallback"


def native_capabilities() -> tuple[str, ...]:
    capabilities: list[str] = []
    if _rust_vision_metrics is not None:
        capabilities.append("vision_metrics")
    if _rust_extended_metrics is not None:
        capabilities.append("extended_metrics")
    if _rust_histogram_summary is not None:
        capabilities.append("histogram_summary")
    if _rust_perceptual_hash is not None:
        capabilities.append("perceptual_hash")
    if _rust_hamming_distance is not None:
        capabilities.append("hamming_distance")
    return tuple(capabilities)


def _online_moments(values: Sequence[float]) -> tuple[float, float]:
    count = 0
    mean = 0.0
    squared_deviation = 0.0
    for value in values:
        count += 1
        delta = value - mean
        mean += delta / count
        squared_deviation += delta * (value - mean)
    if count == 0:
        return 0.0, 0.0
    return mean, max(squared_deviation / count, 0.0)


def _python_luminance_statistics(pixels: bytes) -> tuple[float, float]:
    pixel_count = len(pixels) // 3
    mean = 0.0
    squared_deviation = 0.0

    for index in range(0, len(pixels), 3):
        luminance = (
            0.2126 * pixels[index]
            + 0.7152 * pixels[index + 1]
            + 0.0722 * pixels[index + 2]
        )
        count = (index // 3) + 1
        delta = luminance - mean
        mean += delta / count
        squared_deviation += delta * (luminance - mean)

    return mean, max(squared_deviation / pixel_count, 0.0)


def _python_vision_metrics(pixels: bytes, width: int, height: int) -> VisionMetrics:
    pixel_count = width * height
    luminance = [0.0] * pixel_count
    for index in range(pixel_count):
        offset = index * 3
        luminance[index] = (
            0.2126 * pixels[offset]
            + 0.7152 * pixels[offset + 1]
            + 0.0722 * pixels[offset + 2]
        )
    luminance_mean, luminance_variance = _online_moments(luminance)

    gradient_sum = 0.0
    gradient_sum_squares = 0.0
    horizontal_sum = 0.0
    vertical_sum = 0.0
    edge_count = 0
    gradient_count = 0
    histogram = [0] * _GRADIENT_BUCKET_COUNT

    if width >= 3 and height >= 3:
        for y in range(1, height - 1):
            top = (y - 1) * width
            middle = y * width
            bottom = (y + 1) * width
            for x in range(1, width - 1):
                top_left = luminance[top + x - 1]
                top_center = luminance[top + x]
                top_right = luminance[top + x + 1]
                middle_left = luminance[middle + x - 1]
                middle_right = luminance[middle + x + 1]
                bottom_left = luminance[bottom + x - 1]
                bottom_center = luminance[bottom + x]
                bottom_right = luminance[bottom + x + 1]
                gx = (
                    -top_left
                    - 2.0 * middle_left
                    - bottom_left
                    + top_right
                    + 2.0 * middle_right
                    + bottom_right
                )
                gy = (
                    -top_left
                    - 2.0 * top_center
                    - top_right
                    + bottom_left
                    + 2.0 * bottom_center
                    + bottom_right
                )
                magnitude = math.hypot(gx, gy)
                gradient_sum += magnitude
                gradient_sum_squares += magnitude * magnitude
                horizontal_sum += abs(gx)
                vertical_sum += abs(gy)
                gradient_count += 1
                if magnitude >= _EDGE_MAGNITUDE_THRESHOLD:
                    edge_count += 1
                bucket = min(int(magnitude / _GRADIENT_BUCKET_WIDTH), _GRADIENT_BUCKET_COUNT - 1)
                histogram[bucket] += 1

    if gradient_count:
        gradient_mean = gradient_sum / gradient_count
        tenengrad_mean = gradient_sum_squares / gradient_count
        edge_density = edge_count / gradient_count
        horizontal_gradient_mean = horizontal_sum / gradient_count
        vertical_gradient_mean = vertical_sum / gradient_count
        target = math.ceil(gradient_count * 0.95)
        cumulative = 0
        gradient_p95 = (_GRADIENT_BUCKET_COUNT - 0.5) * _GRADIENT_BUCKET_WIDTH
        for bucket_index, bucket_count in enumerate(histogram):
            cumulative += bucket_count
            if cumulative >= target:
                gradient_p95 = (bucket_index + 0.5) * _GRADIENT_BUCKET_WIDTH
                break
    else:
        gradient_mean = 0.0
        tenengrad_mean = 0.0
        edge_density = 0.0
        horizontal_gradient_mean = 0.0
        vertical_gradient_mean = 0.0
        gradient_p95 = 0.0

    laplacian_count = 0
    laplacian_mean = 0.0
    laplacian_squared_deviation = 0.0
    if width >= 3 and height >= 3:
        for y in range(1, height - 1):
            top = (y - 1) * width
            middle = y * width
            bottom = (y + 1) * width
            for x in range(1, width - 1):
                value = (
                    luminance[top + x]
                    + luminance[bottom + x]
                    + luminance[middle + x - 1]
                    + luminance[middle + x + 1]
                    - 4.0 * luminance[middle + x]
                )
                laplacian_count += 1
                delta = value - laplacian_mean
                laplacian_mean += delta / laplacian_count
                laplacian_squared_deviation += delta * (value - laplacian_mean)
    laplacian_variance = (
        max(laplacian_squared_deviation / laplacian_count, 0.0) if laplacian_count else 0.0
    )

    rg_count = 0
    rg_mean = 0.0
    rg_squared_deviation = 0.0
    yb_mean = 0.0
    yb_squared_deviation = 0.0
    saturation_sum = 0.0
    for offset in range(0, len(pixels), 3):
        red = float(pixels[offset])
        green = float(pixels[offset + 1])
        blue = float(pixels[offset + 2])
        rg = red - green
        yb = 0.5 * (red + green) - blue
        rg_count += 1
        delta = rg - rg_mean
        rg_mean += delta / rg_count
        rg_squared_deviation += delta * (rg - rg_mean)
        delta = yb - yb_mean
        yb_mean += delta / rg_count
        yb_squared_deviation += delta * (yb - yb_mean)
        maximum = max(red, green, blue)
        minimum = min(red, green, blue)
        saturation_sum += 0.0 if maximum == 0.0 else (maximum - minimum) / maximum
    rg_variance = max(rg_squared_deviation / rg_count, 0.0) if rg_count else 0.0
    yb_variance = max(yb_squared_deviation / rg_count, 0.0) if rg_count else 0.0
    colorfulness = math.sqrt(rg_variance + yb_variance) + 0.3 * math.sqrt(
        rg_mean * rg_mean + yb_mean * yb_mean
    )
    saturation_mean = saturation_sum / pixel_count if pixel_count else 0.0

    blocks_x = width // _LOCAL_CONTRAST_BLOCK
    blocks_y = height // _LOCAL_CONTRAST_BLOCK
    block_area = float(_LOCAL_CONTRAST_BLOCK * _LOCAL_CONTRAST_BLOCK)
    block_count = 0
    block_mean = 0.0
    block_squared_deviation = 0.0
    for block_y in range(blocks_y):
        for block_x in range(blocks_x):
            total = 0.0
            for y in range(_LOCAL_CONTRAST_BLOCK):
                row = (
                    block_y * _LOCAL_CONTRAST_BLOCK + y
                ) * width + block_x * _LOCAL_CONTRAST_BLOCK
                for x in range(_LOCAL_CONTRAST_BLOCK):
                    total += luminance[row + x]
            value = total / block_area
            block_count += 1
            delta = value - block_mean
            block_mean += delta / block_count
            block_squared_deviation += delta * (value - block_mean)
    local_contrast_variance = (
        max(block_squared_deviation / block_count, 0.0) if block_count else 0.0
    )
    local_contrast = math.sqrt(local_contrast_variance)

    if width >= 2 and height >= 2:
        middle_x = width // 2
        middle_y = height // 2

        def region_mean(x_start: int, x_end: int, y_start: int, y_end: int) -> float:
            total = 0.0
            count = 0
            for y in range(y_start, y_end):
                row = y * width
                for x in range(x_start, x_end):
                    total += luminance[row + x]
                    count += 1
            return total / count if count else 0.0

        quadrants = (
            region_mean(0, middle_x, 0, middle_y),
            region_mean(middle_x, width, 0, middle_y),
            region_mean(0, middle_x, middle_y, height),
            region_mean(middle_x, width, middle_y, height),
        )
        exposure_balance = min(max(1.0 - (max(quadrants) - min(quadrants)) / 255.0, 0.0), 1.0)
    else:
        exposure_balance = 1.0

    return VisionMetrics(
        luminance_mean=luminance_mean,
        luminance_variance=luminance_variance,
        gradient_mean=gradient_mean,
        gradient_p95=gradient_p95,
        tenengrad_mean=tenengrad_mean,
        laplacian_variance=laplacian_variance,
        edge_density=edge_density,
        colorfulness=colorfulness,
        saturation_mean=saturation_mean,
        local_contrast=local_contrast,
        exposure_balance=exposure_balance,
        horizontal_gradient_mean=horizontal_gradient_mean,
        vertical_gradient_mean=vertical_gradient_mean,
    )


def luminance_statistics(
    rgb_pixels: bytes | bytearray | memoryview | Sequence[int],
) -> tuple[float, float]:
    try:
        values = bytes(rgb_pixels)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError("RGB input must contain byte-compatible channel values.") from exc

    if not values or len(values) % 3:
        raise ValueError("RGB input must contain complete, non-empty pixel triplets.")

    if _rust_luminance_statistics is not None:
        return _rust_luminance_statistics(values)

    return _python_luminance_statistics(values)


def vision_metrics(
    rgb_pixels: bytes | bytearray | memoryview,
    width: int,
    height: int,
) -> VisionMetrics:
    if width < 1 or height < 1:
        raise ValueError("Image width and height must be positive.")
    try:
        values = bytes(rgb_pixels)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError("RGB input must contain byte-compatible channel values.") from exc
    if len(values) != width * height * 3:
        raise ValueError("RGB input length must equal width * height * 3.")

    if _rust_vision_metrics is not None:
        result = _rust_vision_metrics(values, width, height)
        if len(result) != 13:
            raise RuntimeError("The native vision kernel returned an unexpected result shape.")
        return VisionMetrics(*result)

    return _python_vision_metrics(values, width, height)


@dataclass(frozen=True, slots=True)
class HistogramSummary:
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
class ExtendedVisionMetrics:
    luminance_skewness: float
    luminance_kurtosis: float
    illumination_balance: float
    vertical_imbalance: float
    horizontal_imbalance: float
    noise_sigma: float
    noise_quiet_ratio: float
    noise_busy_ratio: float
    blockiness: float
    corner_ratio: float
    corner_maximum: float
    orientation_entropy: float
    dominant_orientation_bin: int
    lbp_entropy: float
    lbp_uniformity: float
    glcm_contrast: float
    glcm_homogeneity: float
    glcm_energy: float
    laplacian_energy: float
    chromatic_ratio: float
    hue_entropy: float
    coarse_entropy: float
    dhash: str
    ahash: str

    def as_mapping(self) -> dict[str, float | int | str]:
        return {
            "luminance_skewness": round(self.luminance_skewness, 5),
            "luminance_kurtosis": round(self.luminance_kurtosis, 5),
            "illumination_balance": round(self.illumination_balance, 5),
            "vertical_imbalance": round(self.vertical_imbalance, 5),
            "horizontal_imbalance": round(self.horizontal_imbalance, 5),
            "noise_sigma": round(self.noise_sigma, 4),
            "noise_quiet_ratio": round(self.noise_quiet_ratio, 5),
            "noise_busy_ratio": round(self.noise_busy_ratio, 5),
            "blockiness": round(self.blockiness, 5),
            "corner_ratio": round(self.corner_ratio, 5),
            "corner_maximum": round(self.corner_maximum, 4),
            "orientation_entropy": round(self.orientation_entropy, 5),
            "dominant_orientation_bin": self.dominant_orientation_bin,
            "lbp_entropy": round(self.lbp_entropy, 5),
            "lbp_uniformity": round(self.lbp_uniformity, 5),
            "glcm_contrast": round(self.glcm_contrast, 5),
            "glcm_homogeneity": round(self.glcm_homogeneity, 5),
            "glcm_energy": round(self.glcm_energy, 5),
            "laplacian_energy": round(self.laplacian_energy, 4),
            "chromatic_ratio": round(self.chromatic_ratio, 5),
            "hue_entropy": round(self.hue_entropy, 5),
            "coarse_entropy": round(self.coarse_entropy, 5),
            "dhash": self.dhash,
            "ahash": self.ahash,
        }


def histogram_summary(
    rgb_pixels: bytes | bytearray | memoryview,
    width: int,
    height: int,
) -> HistogramSummary:
    if width < 1 or height < 1:
        raise ValueError("Image width and height must be positive.")
    try:
        values = bytes(rgb_pixels)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError("RGB input must contain byte-compatible channel values.") from exc
    if len(values) != width * height * 3:
        raise ValueError("RGB input length must equal width * height * 3.")

    if _rust_histogram_summary is not None:
        result = _rust_histogram_summary(values, width, height)
        if len(result) != 6:
            raise RuntimeError("The native histogram kernel returned an unexpected result shape.")
        return HistogramSummary(*result)

    from scope_backend.compute.fallback import python_histogram_summary

    fallback = python_histogram_summary(values)
    return HistogramSummary(*fallback)


def _decode_extended(values: Sequence[float], dhash: str, ahash: str) -> ExtendedVisionMetrics:
    if len(values) != 22:
        raise RuntimeError("The native extended kernel returned an unexpected result shape.")
    return ExtendedVisionMetrics(
        luminance_skewness=values[0],
        luminance_kurtosis=values[1],
        illumination_balance=values[2],
        vertical_imbalance=values[3],
        horizontal_imbalance=values[4],
        noise_sigma=values[5],
        noise_quiet_ratio=values[6],
        noise_busy_ratio=values[7],
        blockiness=values[8],
        corner_ratio=values[9],
        corner_maximum=values[10],
        orientation_entropy=values[11],
        dominant_orientation_bin=int(round(values[12])),
        lbp_entropy=values[13],
        lbp_uniformity=values[14],
        glcm_contrast=values[15],
        glcm_homogeneity=values[16],
        glcm_energy=values[17],
        laplacian_energy=values[18],
        chromatic_ratio=values[19],
        hue_entropy=values[20],
        coarse_entropy=values[21],
        dhash=dhash,
        ahash=ahash,
    )


def extended_metrics(
    rgb_pixels: bytes | bytearray | memoryview,
    width: int,
    height: int,
) -> ExtendedVisionMetrics:
    if width < 1 or height < 1:
        raise ValueError("Image width and height must be positive.")
    try:
        values = bytes(rgb_pixels)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError("RGB input must contain byte-compatible channel values.") from exc
    if len(values) != width * height * 3:
        raise ValueError("RGB input length must equal width * height * 3.")

    if _rust_extended_metrics is not None:
        raw_values, dhash, ahash = _rust_extended_metrics(values, width, height)
        return _decode_extended(raw_values, dhash, ahash)

    from scope_backend.compute.fallback import python_extended_metrics

    fallback_values, fallback_dhash, fallback_ahash = python_extended_metrics(
        values, width, height
    )
    return _decode_extended(fallback_values, fallback_dhash, fallback_ahash)


def perceptual_hash_native(
    rgb_pixels: bytes | bytearray | memoryview,
    width: int,
    height: int,
) -> str:
    if width < 1 or height < 1:
        raise ValueError("Image width and height must be positive.")
    values = bytes(rgb_pixels)
    if len(values) != width * height * 3:
        raise ValueError("RGB input length must equal width * height * 3.")
    if _rust_perceptual_hash is not None:
        return _rust_perceptual_hash(values, width, height)
    from scope_backend.compute.fallback import python_extended_metrics

    _, dhash, _ = python_extended_metrics(values, width, height)
    return dhash


def hash_hamming_distance(first: str, second: str) -> int:
    if _rust_hamming_distance is not None:
        return _rust_hamming_distance(first, second)
    if len(first) != 16 or len(second) != 16:
        raise ValueError("Perceptual hashes must contain exactly 16 hexadecimal characters.")
    try:
        return (int(first, 16) ^ int(second, 16)).bit_count()
    except ValueError as exc:
        raise ValueError("Perceptual hashes must contain only hexadecimal characters.") from exc
