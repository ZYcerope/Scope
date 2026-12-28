from collections.abc import Callable, Sequence

_RustStatistics = Callable[[bytes], tuple[float, float]]
_rust_luminance_statistics: _RustStatistics | None

try:
    from scope_compute import luminance_statistics as _rust_luminance_statistics
except (ImportError, OSError):
    _rust_luminance_statistics = None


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
