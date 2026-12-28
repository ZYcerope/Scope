from __future__ import annotations

import math

from scope_backend.compute.native import VisionMetrics, vision_metrics

_ORIENTATION_BINS = 8
_LBP_BIN_COUNT = 59
_GLCM_LEVELS = 16
_COARSE_BINS = 32


def _luminance_map(rgb: bytes, width: int, height: int) -> list[float]:
    plane = [0.0] * (width * height)
    for index in range(width * height):
        offset = index * 3
        plane[index] = (
            0.2126 * rgb[offset] + 0.7152 * rgb[offset + 1] + 0.0722 * rgb[offset + 2]
        )
    return plane


def python_histogram_summary(
    rgb: bytes,
) -> tuple[float, float, float, float, float, float]:
    counts = [0] * 256
    pixel_count = len(rgb) // 3
    if pixel_count == 0:
        return 0.0, 0.0, 0.0, 0.0, 0.0, 0.0
    for offset in range(0, len(rgb), 3):
        luminance = (
            0.2126 * rgb[offset] + 0.7152 * rgb[offset + 1] + 0.0722 * rgb[offset + 2]
        )
        bin_index = min(max(int(luminance + 0.5), 0), 255)
        counts[bin_index] += 1
    total = float(pixel_count)
    shadows = 0
    highlights = 0
    entropy = 0.0
    for index, count in enumerate(counts):
        if index < 8:
            shadows += count
        if index > 247:
            highlights += count
        if count:
            probability = count / total
            entropy -= probability * math.log2(probability)
    target05 = (pixel_count * 5 + 99) // 100
    target50 = (pixel_count * 50 + 99) // 100
    target95 = (pixel_count * 95 + 99) // 100
    p05 = 0
    p50 = 0
    p95 = 255
    found05 = False
    found50 = False
    found95 = False
    cumulative = 0
    for index, count in enumerate(counts):
        cumulative += count
        if not found05 and cumulative >= target05:
            p05 = index
            found05 = True
        if not found50 and cumulative >= target50:
            p50 = index
            found50 = True
        if not found95 and cumulative >= target95:
            p95 = index
            found95 = True
    return (
        shadows / total,
        highlights / total,
        entropy,
        p50 / 255.0,
        p05 / 255.0,
        p95 / 255.0,
    )


def _coarse_entropy(rgb: bytes) -> float:
    bins = [0] * _COARSE_BINS
    count = 0
    for offset in range(0, len(rgb), 3):
        luminance = (
            0.2126 * rgb[offset] + 0.7152 * rgb[offset + 1] + 0.0722 * rgb[offset + 2]
        )
        bins[min(int(luminance // 8.0), _COARSE_BINS - 1)] += 1
        count += 1
    if count == 0:
        return 0.0
    entropy = 0.0
    for value in bins:
        if value:
            probability = value / count
            entropy -= probability * math.log2(probability)
    return entropy


def _luminance_shape(plane: list[float], width: int, height: int) -> tuple[float, float]:
    count = len(plane)
    if count == 0:
        return 0.0, 0.0
    mean = sum(plane) / count
    second = 0.0
    third = 0.0
    fourth = 0.0
    for value in plane:
        delta = value - mean
        squared = delta * delta
        second += squared
        third += squared * delta
        fourth += squared * squared
    deviation = math.sqrt(max(second / count, 0.0))
    if deviation <= 0.0:
        return 0.0, 0.0
    skewness = (third / count) / deviation**3
    kurtosis = (fourth / count) / deviation**4 - 3.0
    return skewness, kurtosis


def _exposure_imbalance(plane: list[float], width: int, height: int) -> tuple[float, float]:
    middle_x = width // 2
    middle_y = height // 2

    def region_mean(x_start: int, x_end: int, y_start: int, y_end: int) -> float:
        total = 0.0
        count = 0
        for y in range(y_start, y_end):
            row = y * width
            for x in range(x_start, x_end):
                total += plane[row + x]
                count += 1
        return total / count if count else 0.0

    top_left = region_mean(0, middle_x, 0, middle_y)
    top_right = region_mean(middle_x, width, 0, middle_y)
    bottom_left = region_mean(0, middle_x, middle_y, height)
    bottom_right = region_mean(middle_x, width, middle_y, height)
    top = 0.5 * (top_left + top_right)
    bottom = 0.5 * (bottom_left + bottom_right)
    left = 0.5 * (top_left + bottom_left)
    right = 0.5 * (top_right + bottom_right)
    return (top - bottom) / 255.0, (left - right) / 255.0


def _noise(plane: list[float], width: int, height: int) -> tuple[float, float, float]:
    if width < 3 or height < 3:
        return 0.0, 0.0, 0.0
    absolute_sum = 0.0
    response_sum = 0.0
    response_squares = 0.0
    quiet = 0
    busy = 0
    count = 0
    for y in range(1, height - 1):
        for x in range(1, width - 1):
            center = plane[y * width + x]
            neighbour_mean = 0.25 * (
                plane[y * width + x - 1]
                + plane[y * width + x + 1]
                + plane[(y - 1) * width + x]
                + plane[(y + 1) * width + x]
            )
            absolute = abs(center - neighbour_mean)
            absolute_sum += absolute
            if absolute < 2.0:
                quiet += 1
            if absolute >= 16.0:
                busy += 1
            count += 1
    for y in range(1, height - 1):
        top = (y - 1) * width
        middle = y * width
        bottom = (y + 1) * width
        for x in range(1, width - 1):
            response = (
                plane[top + x - 1]
                - 2.0 * plane[top + x]
                + plane[top + x + 1]
                - 2.0 * plane[middle + x - 1]
                + 4.0 * plane[middle + x]
                - 2.0 * plane[middle + x + 1]
                + plane[bottom + x - 1]
                - 2.0 * plane[bottom + x]
                + plane[bottom + x + 1]
            )
            response_sum += abs(response)
            response_squares += response * response
    total = float(count)
    mean_response = response_sum / total
    response_variance = max(response_squares / total - mean_response * mean_response, 0.0)
    sigma = math.sqrt(math.pi / 2.0) / 6.0 * (mean_response + math.sqrt(response_variance) * 0.05)
    return sigma, quiet / total, busy / total


def _blockiness(plane: list[float], width: int, height: int) -> float:
    if width < 16 or height < 16:
        return 0.0
    boundary_sum = 0.0
    boundary_count = 0
    internal_sum = 0.0
    internal_count = 0
    for y in range(height):
        row = y * width
        for x in range(1, width):
            difference = abs(plane[row + x] - plane[row + x - 1])
            if x % 8 == 0:
                boundary_sum += difference
                boundary_count += 1
            else:
                internal_sum += difference
                internal_count += 1
    for x in range(width):
        for y in range(1, height):
            difference = abs(plane[y * width + x] - plane[(y - 1) * width + x])
            if y % 8 == 0:
                boundary_sum += difference
                boundary_count += 1
            else:
                internal_sum += difference
                internal_count += 1
    boundary = boundary_sum / boundary_count if boundary_count else 0.0
    internal = internal_sum / internal_count if internal_count else 0.0
    return boundary / internal if internal > 0.0 else 1.0


def _corners(plane: list[float], width: int, height: int) -> tuple[float, float]:
    if width < 3 or height < 3:
        return 0.0, 0.0
    corners = 0
    rows = 0
    maximum = 0.0
    inner = width - 2
    for y in range(1, height - 1):
        ixx = 0.0
        iyy = 0.0
        ixy = 0.0
        for x in range(1, width - 1):
            gx = plane[y * width + x + 1] - plane[y * width + x - 1]
            gy = plane[(y + 1) * width + x] - plane[(y - 1) * width + x]
            ixx += gx * gx
            iyy += gy * gy
            ixy += gx * gy
        ixx /= inner
        iyy /= inner
        ixy /= inner
        response = ixx * iyy - ixy * ixy - 0.04 * (ixx + iyy) ** 2
        rows += 1
        if response > maximum:
            maximum = response
        if response > 1.0:
            corners += 1
    return corners / rows, maximum


def _orientation(plane: list[float], width: int, height: int) -> tuple[float, int]:
    bins = [0] * _ORIENTATION_BINS
    samples = 0
    step = 2.0 * math.pi / _ORIENTATION_BINS
    for y in range(1, height - 1):
        top = (y - 1) * width
        middle = y * width
        bottom = (y + 1) * width
        for x in range(1, width - 1):
            gx = (
                -plane[top + x - 1]
                - 2.0 * plane[middle + x - 1]
                - plane[bottom + x - 1]
                + plane[top + x + 1]
                + 2.0 * plane[middle + x + 1]
                + plane[bottom + x + 1]
            )
            gy = (
                -plane[top + x - 1]
                - 2.0 * plane[top + x]
                - plane[top + x + 1]
                + plane[bottom + x - 1]
                + 2.0 * plane[bottom + x]
                + plane[bottom + x + 1]
            )
            if math.hypot(gx, gy) >= 32.0:
                angle = math.atan2(gy, gx)
                if angle < 0.0:
                    angle += 2.0 * math.pi
                bins[min(int(angle / step), _ORIENTATION_BINS - 1)] += 1
                samples += 1
    total = float(samples) if samples else 1.0
    entropy = 0.0
    dominant = 0
    best = 0
    for index, count in enumerate(bins):
        if count > best:
            best = count
            dominant = index
        if count:
            probability = count / total
            entropy -= probability * math.log2(probability)
    return entropy, dominant


def _lbp(plane: list[float], width: int, height: int) -> tuple[float, float]:
    histogram = [0] * _LBP_BIN_COUNT
    total = 0
    if width >= 3 and height >= 3:
        for y in range(1, height - 1):
            for x in range(1, width - 1):
                center = plane[y * width + x]
                neighbours = (
                    plane[(y - 1) * width + x - 1],
                    plane[(y - 1) * width + x],
                    plane[(y - 1) * width + x + 1],
                    plane[y * width + x + 1],
                    plane[(y + 1) * width + x + 1],
                    plane[(y + 1) * width + x],
                    plane[(y + 1) * width + x - 1],
                    plane[y * width + x - 1],
                )
                code = 0
                for index, neighbour in enumerate(neighbours):
                    if neighbour >= center:
                        code |= 1 << index
                transitions = 0
                for index in range(8):
                    if ((code >> index) & 1) != ((code >> ((index + 1) % 8)) & 1):
                        transitions += 1
                bucket = (
                    sum(1 for neighbour in neighbours if neighbour >= center)
                    if transitions <= 2
                    else 58
                )
                histogram[min(bucket, _LBP_BIN_COUNT - 1)] += 1
                total += 1
    if total == 0:
        return 0.0, 0.0
    entropy = 0.0
    for count in histogram:
        if count:
            probability = count / total
            entropy -= probability * math.log2(probability)
    uniformity = sum(histogram[: _LBP_BIN_COUNT - 1]) / total
    return entropy, uniformity


def _glcm(plane: list[float], width: int, height: int) -> tuple[float, float, float]:
    matrix = [[0.0] * _GLCM_LEVELS for _ in range(_GLCM_LEVELS)]
    count = 0.0
    if width > 1 and height > 0:
        for y in range(height):
            for x in range(width - 1):
                first = min(max(int(plane[y * width + x] // 16.0), 0), _GLCM_LEVELS - 1)
                second = min(max(int(plane[y * width + x + 1] // 16.0), 0), _GLCM_LEVELS - 1)
                matrix[first][second] += 1.0
                count += 1.0
    if count == 0.0:
        return 0.0, 0.0, 0.0
    for row in matrix:
        for index in range(_GLCM_LEVELS):
            row[index] /= count
    contrast = 0.0
    energy = 0.0
    homogeneity = 0.0
    for i in range(_GLCM_LEVELS):
        for j in range(_GLCM_LEVELS):
            probability = matrix[i][j]
            if probability > 0.0:
                difference = abs(i - j)
                contrast += probability * difference * difference
                energy += probability * probability
                homogeneity += probability / (1.0 + difference)
    return contrast, homogeneity, energy


def _laplacian_energy(plane: list[float], width: int, height: int) -> float:
    if width < 3 or height < 3:
        return 0.0
    total = 0.0
    count = 0
    for y in range(1, height - 1):
        top = (y - 1) * width
        middle = y * width
        bottom = (y + 1) * width
        for x in range(1, width - 1):
            response = (
                plane[top + x]
                + plane[bottom + x]
                + plane[middle + x - 1]
                + plane[middle + x + 1]
                - 4.0 * plane[middle + x]
            )
            total += response * response
            count += 1
    return total / count if count else 0.0


def _hue_statistics(rgb: bytes) -> tuple[float, float]:
    bins = [0] * 12
    chromatic = 0
    count = 0
    for offset in range(0, len(rgb), 3):
        red = float(rgb[offset])
        green = float(rgb[offset + 1])
        blue = float(rgb[offset + 2])
        maximum = max(red, green, blue)
        minimum = min(red, green, blue)
        saturation = (maximum - minimum) / maximum if maximum > 0.0 else 0.0
        if saturation >= 0.25:
            chroma = maximum - minimum
            if chroma <= 0.0:
                hue = 0.0
            elif maximum == red:
                hue = ((green - blue) / chroma) % 6.0
            elif maximum == green:
                hue = (blue - red) / chroma + 2.0
            else:
                hue = (red - green) / chroma + 4.0
            angle = (hue * 60.0) % 360.0
            if angle < 0.0:
                angle += 360.0
            bins[min(int(angle // 30.0), 11)] += 1
            chromatic += 1
        count += 1
    if count == 0:
        return 0.0, 0.0
    entropy = 0.0
    if chromatic > 0:
        for value in bins:
            if value:
                probability = value / chromatic
                entropy -= probability * math.log2(probability)
    return chromatic / count, entropy


def _descriptor_hashes(plane: list[float], width: int, height: int) -> tuple[str, str]:
    def block_mean(target_width: int, target_height: int) -> list[float]:
        samples: list[float] = []
        for target_y in range(target_height):
            y_start = target_y * height / target_height
            y_end = max(int((target_y + 1) * height / target_height), int(y_start) + 1)
            for target_x in range(target_width):
                x_start = target_x * width / target_width
                x_end = max(int((target_x + 1) * width / target_width), int(x_start) + 1)
                total = 0.0
                count = 0
                for y in range(int(y_start), min(y_end, height)):
                    for x in range(int(x_start), min(x_end, width)):
                        total += plane[y * width + x]
                        count += 1
                samples.append(total / count if count else 0.0)
        return samples

    dhash_values = block_mean(9, 8)
    dhash_bits = 0
    for row in range(8):
        for column in range(8):
            left = dhash_values[row * 9 + column]
            right = dhash_values[row * 9 + column + 1]
            dhash_bits = (dhash_bits << 1) | int(left > right)

    ahash_values = block_mean(8, 8)
    ahash_mean = sum(ahash_values) / len(ahash_values)
    ahash_bits = 0
    for value in ahash_values:
        ahash_bits = (ahash_bits << 1) | int(value >= ahash_mean)
    return f"{dhash_bits & ((1 << 64) - 1):016x}", f"{ahash_bits & ((1 << 64) - 1):016x}"


def python_extended_metrics(
    pixels: bytes, width: int, height: int
) -> tuple[tuple[float, ...], str, str]:
    base: VisionMetrics = vision_metrics(pixels, width, height)
    plane = _luminance_map(pixels, width, height)
    skewness, kurtosis = _luminance_shape(plane, width, height)
    vertical, horizontal = _exposure_imbalance(plane, width, height)
    noise_sigma, quiet_ratio, busy_ratio = _noise(plane, width, height)
    blockiness = _blockiness(plane, width, height)
    corner_ratio, corner_maximum = _corners(plane, width, height)
    orientation_entropy, dominant_bin = _orientation(plane, width, height)
    lbp_entropy, lbp_uniformity = _lbp(plane, width, height)
    glcm_contrast, glcm_homogeneity, glcm_energy = _glcm(plane, width, height)
    chromatic_ratio, hue_entropy = _hue_statistics(pixels)
    values = (
        skewness,
        kurtosis,
        base.exposure_balance,
        vertical,
        horizontal,
        noise_sigma,
        quiet_ratio,
        busy_ratio,
        blockiness,
        corner_ratio,
        corner_maximum,
        orientation_entropy,
        float(dominant_bin),
        lbp_entropy,
        lbp_uniformity,
        glcm_contrast,
        glcm_homogeneity,
        glcm_energy,
        _laplacian_energy(plane, width, height),
        chromatic_ratio,
        hue_entropy,
        _coarse_entropy(pixels),
    )
    dhash, ahash = _descriptor_hashes(plane, width, height)
    return values, dhash, ahash
