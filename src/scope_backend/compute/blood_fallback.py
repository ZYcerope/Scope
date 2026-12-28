from __future__ import annotations

import math

from scope_backend.compute.blood_kernels import (
    ColorReport,
    ContrastReport,
    ExposureReport,
    FocusReport,
    GridReport,
    HistogramReport,
    NoiseReport,
    OrientationReport,
    QuadrantReport,
    ToneReport,
    UniformityReport,
)

_ORIENTATION_BINS = 8
_ORIENTATION_STEP = 2.0 * math.pi / _ORIENTATION_BINS
_STRONG_EDGE_THRESHOLD = 32.0
_VERY_STRONG_EDGE_THRESHOLD = 64.0


def _luminance_map(rgb: bytes, width: int, height: int) -> list[float]:
    plane = [0.0] * (width * height)
    for index in range(width * height):
        offset = index * 3
        plane[index] = (
            0.2126 * rgb[offset] + 0.7152 * rgb[offset + 1] + 0.0722 * rgb[offset + 2]
        )
    return plane


def _luminance_histogram(rgb: bytes) -> tuple[list[int], int]:
    histogram = [0] * 256
    pixel_count = len(rgb) // 3
    for offset in range(0, len(rgb), 3):
        value = int(
            0.2126 * rgb[offset] + 0.7152 * rgb[offset + 1] + 0.0722 * rgb[offset + 2] + 0.5
        )
        histogram[min(max(value, 0), 255)] += 1
    return histogram, pixel_count


def _percentile(histogram: list[int], pixel_count: int, percentage: int) -> int:
    target = (pixel_count * percentage + 99) // 100
    cumulative = 0
    for value, count in enumerate(histogram):
        cumulative += count
        if cumulative >= target:
            return value
    return 255


def exposure_report(rgb: bytes) -> ExposureReport:
    histogram, pixel_count = _luminance_histogram(rgb)
    total = float(pixel_count)
    shadow_count = sum(histogram[:8])
    highlight_count = sum(histogram[248:])
    entropy = 0.0
    for count in histogram:
        if count:
            probability = count / total
            entropy -= probability * math.log2(probability)
    return ExposureReport(
        shadow_clip_ratio=shadow_count / total,
        highlight_clip_ratio=highlight_count / total,
        entropy_bits=entropy,
        median_luminance=_percentile(histogram, pixel_count, 50) / 255.0,
        p05_luminance=_percentile(histogram, pixel_count, 5) / 255.0,
        p95_luminance=_percentile(histogram, pixel_count, 95) / 255.0,
    )


def tone_report(rgb: bytes) -> ToneReport:
    histogram, pixel_count = _luminance_histogram(rgb)
    total = float(pixel_count)
    mean = sum(value * count for value, count in enumerate(histogram)) / total
    minimum = next(value for value, count in enumerate(histogram) if count)
    maximum = next(value for value in range(255, -1, -1) if histogram[value])
    second = 0.0
    third = 0.0
    fourth = 0.0
    for value, count in enumerate(histogram):
        if count:
            delta = value - mean
            weight = count / total
            delta_squared = delta * delta
            second += delta_squared * weight
            third += delta_squared * delta * weight
            fourth += delta_squared * delta_squared * weight
    deviation = math.sqrt(max(second, 0.0))
    skewness = 0.0
    kurtosis = 0.0
    if deviation > 0.0:
        skewness = third / (deviation**3)
        kurtosis = fourth / (deviation**4) - 3.0
    return ToneReport(
        mean=mean,
        stddev=deviation,
        skewness=skewness,
        kurtosis=kurtosis,
        minimum=float(minimum),
        maximum=float(maximum),
        p10=_percentile(histogram, pixel_count, 10) / 255.0,
        p25=_percentile(histogram, pixel_count, 25) / 255.0,
        p75=_percentile(histogram, pixel_count, 75) / 255.0,
        p90=_percentile(histogram, pixel_count, 90) / 255.0,
    )


def color_report(rgb: bytes) -> ColorReport:
    pixel_count = len(rgb) // 3
    total = float(pixel_count)
    saturation_sum = 0.0
    saturation_squares = 0.0
    chromatic = 0
    rg_sum = 0.0
    rg_squares = 0.0
    yb_sum = 0.0
    yb_squares = 0.0
    for offset in range(0, len(rgb), 3):
        red = float(rgb[offset])
        green = float(rgb[offset + 1])
        blue = float(rgb[offset + 2])
        rg = red - green
        yb = 0.5 * (red + green) - blue
        rg_sum += rg
        rg_squares += rg * rg
        yb_sum += yb
        yb_squares += yb * yb
        maximum = max(red, green, blue)
        minimum = min(red, green, blue)
        saturation = (maximum - minimum) / maximum if maximum > 0.0 else 0.0
        saturation_sum += saturation
        saturation_squares += saturation * saturation
        if saturation >= 0.25:
            chromatic += 1
    saturation_mean = saturation_sum / total
    rg_mean = rg_sum / total
    yb_mean = yb_sum / total
    rg_variance = max(rg_squares / total - rg_mean * rg_mean, 0.0)
    yb_variance = max(yb_squares / total - yb_mean * yb_mean, 0.0)
    return ColorReport(
        saturation_mean=saturation_mean,
        saturation_stddev=math.sqrt(max(saturation_squares / total - saturation_mean**2, 0.0)),
        red_green_mean=rg_mean,
        red_green_variance=rg_variance,
        yellow_blue_mean=yb_mean,
        yellow_blue_variance=yb_variance,
        colorfulness=math.sqrt(rg_variance + yb_variance)
        + 0.3 * math.sqrt(rg_mean * rg_mean + yb_mean * yb_mean),
        chromatic_ratio=chromatic / total,
    )


def histogram_report(rgb: bytes) -> HistogramReport:
    histogram, pixel_count = _luminance_histogram(rgb)
    bins = [0] * 32
    luminance_sum = 0.0
    luminance_squares = 0.0
    for value, count in enumerate(histogram):
        if count:
            buckets = min(value // 8, 31)
            bins[buckets] += count
            luminance_sum += value * count
            luminance_squares += value * value * count
    total = float(pixel_count)
    dominant_bin = max(range(32), key=lambda index: bins[index])
    entropy = 0.0
    for count in bins:
        if count:
            probability = count / total
            entropy -= probability * math.log2(probability)
    mean = luminance_sum / total
    return HistogramReport(
        bins=tuple(count / total for count in bins),
        mean=mean,
        stddev=math.sqrt(max(luminance_squares / total - mean * mean, 0.0)),
        entropy_bits=entropy,
        dominant_bin=dominant_bin,
    )


def contrast_report(rgb: bytes) -> ContrastReport:
    pixel_count = len(rgb) // 3
    total = float(pixel_count)
    sums = [0.0, 0.0, 0.0]
    squares = [0.0, 0.0, 0.0]
    shadows = [0, 0, 0]
    highlights = [0, 0, 0]
    global_shadow = 0
    global_highlight = 0
    for offset in range(0, len(rgb), 3):
        red = float(rgb[offset])
        green = float(rgb[offset + 1])
        blue = float(rgb[offset + 2])
        channels = (red, green, blue)
        for channel_index, channel in enumerate(channels):
            sums[channel_index] += channel
            squares[channel_index] += channel * channel
            if channel < 8.0:
                shadows[channel_index] += 1
            if channel > 247.0:
                highlights[channel_index] += 1
        luminance = 0.2126 * red + 0.7152 * green + 0.0722 * blue
        if luminance < 8.0:
            global_shadow += 1
        if luminance > 247.0:
            global_highlight += 1
    means = [value / total for value in sums]
    deviations = [
        math.sqrt(max(squares[index] / total - means[index] ** 2, 0.0)) for index in range(3)
    ]
    return ContrastReport(
        red_mean=means[0],
        green_mean=means[1],
        blue_mean=means[2],
        red_stddev=deviations[0],
        green_stddev=deviations[1],
        blue_stddev=deviations[2],
        red_shadow_ratio=shadows[0] / total,
        green_shadow_ratio=shadows[1] / total,
        blue_shadow_ratio=shadows[2] / total,
        red_highlight_ratio=highlights[0] / total,
        green_highlight_ratio=highlights[1] / total,
        blue_highlight_ratio=highlights[2] / total,
        shadow_clip_ratio=global_shadow / total,
        highlight_clip_ratio=global_highlight / total,
    )


def quadrant_report(rgb: bytes, width: int, height: int) -> QuadrantReport:
    plane = _luminance_map(rgb, width, height)
    middle_x = width // 2
    middle_y = height // 2
    sums = [0.0, 0.0, 0.0, 0.0]
    counts = [0, 0, 0, 0]
    for y in range(height):
        for x in range(width):
            index = (2 if y >= middle_y else 0) + (1 if x >= middle_x else 0)
            sums[index] += plane[y * width + x]
            counts[index] += 1
    quadrants = tuple(
        (sums[index] / counts[index] / 255.0) if counts[index] else 0.0 for index in range(4)
    )
    values = [value * 255.0 for value in quadrants]
    balance = min(max(1.0 - (max(values) - min(values)) / 255.0, 0.0), 1.0)
    top = (quadrants[0] + quadrants[1]) * 0.5
    bottom = (quadrants[2] + quadrants[3]) * 0.5
    left = (quadrants[0] + quadrants[2]) * 0.5
    right = (quadrants[1] + quadrants[3]) * 0.5
    return QuadrantReport(
        quadrants=(quadrants[0], quadrants[1], quadrants[2], quadrants[3]),
        balance=balance,
        vertical_imbalance=top - bottom,
        horizontal_imbalance=left - right,
    )


def focus_report(rgb: bytes, width: int, height: int) -> FocusReport:
    plane = _luminance_map(rgb, width, height)
    gradient_sum = 0.0
    gradient_squares = 0.0
    laplacian_count = 0
    laplacian_mean = 0.0
    laplacian_squares = 0.0
    laplacian_abs = 0.0
    edges32 = 0
    edges64 = 0
    for y in range(1, height - 1):
        top = (y - 1) * width
        middle = y * width
        bottom = (y + 1) * width
        for x in range(1, width - 1):
            top_left = plane[top + x - 1]
            top_center = plane[top + x]
            top_right = plane[top + x + 1]
            middle_left = plane[middle + x - 1]
            middle_center = plane[middle + x]
            middle_right = plane[middle + x + 1]
            bottom_left = plane[bottom + x - 1]
            bottom_center = plane[bottom + x]
            bottom_right = plane[bottom + x + 1]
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
            gradient_squares += magnitude * magnitude
            if magnitude >= _STRONG_EDGE_THRESHOLD:
                edges32 += 1
            if magnitude >= _VERY_STRONG_EDGE_THRESHOLD:
                edges64 += 1
            laplacian = (
                top_center + bottom_center + middle_left + middle_right - 4.0 * middle_center
            )
            laplacian_count += 1
            delta = laplacian - laplacian_mean
            laplacian_mean += delta / laplacian_count
            laplacian_squares += delta * (laplacian - laplacian_mean)
            laplacian_abs += abs(laplacian)
    count = float(laplacian_count)
    return FocusReport(
        gradient_mean=gradient_sum / count,
        tenengrad_mean=gradient_squares / count,
        laplacian_variance=max(laplacian_squares / count, 0.0),
        edge_density=edges32 / count,
        strong_edge_density=edges64 / count,
        laplacian_mean_abs=laplacian_abs / count,
    )


def noise_report(rgb: bytes, width: int, height: int) -> NoiseReport:
    plane = _luminance_map(rgb, width, height)
    count = 0
    residual_sum = 0.0
    residual_squares = 0.0
    absolute_sum = 0.0
    quiet = 0
    busy = 0
    for y in range(1, height - 1):
        top = (y - 1) * width
        middle = y * width
        bottom = (y + 1) * width
        for x in range(1, width - 1):
            center = plane[middle + x]
            neighbour_mean = 0.25 * (
                plane[middle + x - 1]
                + plane[middle + x + 1]
                + plane[top + x]
                + plane[bottom + x]
            )
            residual = center - neighbour_mean
            absolute = abs(residual)
            count += 1
            residual_sum += residual
            residual_squares += residual * residual
            absolute_sum += absolute
            if absolute < 2.0:
                quiet += 1
            if absolute >= 16.0:
                busy += 1
    mean = residual_sum / count
    deviation = math.sqrt(max(residual_squares / count - mean * mean, 0.0))
    return NoiseReport(
        residual_mean_abs=absolute_sum / count,
        residual_stddev=deviation,
        noise_sigma=deviation,
        quiet_ratio=quiet / count,
        busy_ratio=busy / count,
    )


def orientation_report(rgb: bytes, width: int, height: int) -> OrientationReport:
    plane = _luminance_map(rgb, width, height)
    bins = [0] * _ORIENTATION_BINS
    samples = 0
    for y in range(1, height - 1):
        top = (y - 1) * width
        middle = y * width
        bottom = (y + 1) * width
        for x in range(1, width - 1):
            top_left = plane[top + x - 1]
            top_center = plane[top + x]
            top_right = plane[top + x + 1]
            middle_left = plane[middle + x - 1]
            middle_right = plane[middle + x + 1]
            bottom_left = plane[bottom + x - 1]
            bottom_center = plane[bottom + x]
            bottom_right = plane[bottom + x + 1]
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
            if math.hypot(gx, gy) >= _STRONG_EDGE_THRESHOLD:
                samples += 1
                angle = math.atan2(gy, gx)
                if angle < 0.0:
                    angle += 2.0 * math.pi
                bins[min(int(angle / _ORIENTATION_STEP), _ORIENTATION_BINS - 1)] += 1
    total = float(samples) if samples else 1.0
    dominant_bin = max(range(_ORIENTATION_BINS), key=lambda index: bins[index])
    return OrientationReport(
        bins=tuple(count / total for count in bins),
        dominant_bin=dominant_bin,
    )


def uniformity_report(rgb: bytes, width: int, height: int) -> UniformityReport:
    plane = _luminance_map(rgb, width, height)
    blocks_x = width // 8
    blocks_y = height // 8
    block_count = blocks_x * blocks_y
    mean_sum = 0.0
    mean_squares = 0.0
    minimum = 255.0
    maximum = 0.0
    flat_blocks = 0
    busy_blocks = 0
    for block_y in range(blocks_y):
        for block_x in range(blocks_x):
            block_sum = 0.0
            block_square_sum = 0.0
            for dy in range(8):
                row = (block_y * 8 + dy) * width + block_x * 8
                for dx in range(8):
                    value = plane[row + dx]
                    block_sum += value
                    block_square_sum += value * value
            mean = block_sum / 64.0
            deviation = math.sqrt(max(block_square_sum / 64.0 - mean * mean, 0.0))
            mean_sum += mean
            mean_squares += mean * mean
            minimum = min(minimum, mean)
            maximum = max(maximum, mean)
            if deviation < 4.0:
                flat_blocks += 1
            if deviation >= 24.0:
                busy_blocks += 1
    total = float(block_count)
    grand_mean = mean_sum / total
    return UniformityReport(
        block_mean=grand_mean,
        block_stddev=math.sqrt(max(mean_squares / total - grand_mean * grand_mean, 0.0)),
        block_range=maximum - minimum,
        flat_block_ratio=flat_blocks / total,
        busy_block_ratio=busy_blocks / total,
        block_count=block_count,
    )


def grid_report(rgb: bytes, width: int, height: int) -> GridReport:
    plane = _luminance_map(rgb, width, height)
    sums = [0.0] * 16
    counts = [0] * 16
    for y in range(height):
        cell_y = y * 4 // height
        for x in range(width):
            cell = cell_y * 4 + (x * 4 // width)
            sums[cell] += plane[y * width + x]
            counts[cell] += 1
    cells = tuple(
        (sums[index] / counts[index] / 255.0) if counts[index] else 0.0 for index in range(16)
    )
    return GridReport(cells=cells)
