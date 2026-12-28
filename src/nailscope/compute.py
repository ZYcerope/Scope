from collections.abc import Sequence

try:
    from nailscope_compute import luminance_statistics as rust_luminance_statistics
except ImportError:
    rust_luminance_statistics = None


def luminance_statistics(rgb_pixels: bytes | Sequence[int]) -> tuple[float, float]:
    values = bytes(rgb_pixels)
    if not values or len(values) % 3:
        raise ValueError("RGB input must contain complete, non-empty pixel triplets.")

    if rust_luminance_statistics is not None:
        return rust_luminance_statistics(list(values))

    pixel_count = len(values) // 3
    total = 0.0
    squared_total = 0.0
    for index in range(0, len(values), 3):
        luminance = (
            0.2126 * values[index]
            + 0.7152 * values[index + 1]
            + 0.0722 * values[index + 2]
        )
        total += luminance
        squared_total += luminance * luminance

    mean = total / pixel_count
    variance = max((squared_total / pixel_count) - mean * mean, 0.0)
    return mean, variance
