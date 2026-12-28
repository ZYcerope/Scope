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

_rust_luminance_statistics: _RustStatistics | None
_rust_vision_metrics: _RustVision | None

try:
    from scope_compute import (
        luminance_statistics as _rust_luminance_statistics,
        vision_metrics as _rust_vision_metrics,
    )
except (ImportError, OSError):
    _rust_luminance_statistics = None
    _rust_vision_metrics = None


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
