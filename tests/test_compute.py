import pytest

from scope_backend.compute import vision_metrics


def test_uniform_white_pixels_have_zero_variance() -> None:
    pixels = bytes([255, 255, 255] * 16)
    metrics = vision_metrics(pixels, 4, 4)
    assert metrics.luminance_mean == pytest.approx(255.0)
    assert metrics.luminance_variance == pytest.approx(0.0)


def test_black_and_white_pixels_have_expected_statistics() -> None:
    pixels = bytes([0, 0, 0, 255, 255, 255])
    metrics = vision_metrics(pixels, 2, 1)
    assert metrics.luminance_mean == pytest.approx(127.5)
    assert metrics.luminance_variance == pytest.approx(16256.25)


def test_vision_metrics_on_uniform_image() -> None:
    pixels = bytes([120, 120, 120] * (16 * 16))
    metrics = vision_metrics(pixels, 16, 16)
    assert metrics.luminance_mean == pytest.approx(120.0, abs=0.1)
    assert metrics.luminance_variance == pytest.approx(0.0, abs=0.001)
    assert metrics.gradient_mean == pytest.approx(0.0, abs=0.001)
    assert metrics.laplacian_variance == pytest.approx(0.0, abs=0.001)
    assert metrics.edge_density == pytest.approx(0.0, abs=0.001)
    assert metrics.colorfulness == pytest.approx(0.0, abs=0.001)
    assert metrics.saturation_mean == pytest.approx(0.0, abs=0.001)
    assert metrics.exposure_balance == pytest.approx(1.0, abs=0.001)


def test_vision_metrics_detects_edges_and_focus() -> None:
    width = 24
    height = 24
    rows: list[int] = []
    for _ in range(height):
        for x in range(width):
            rows.extend([255, 255, 255] if x >= width // 2 else [0, 0, 0])
    metrics = vision_metrics(bytes(rows), width, height)
    assert metrics.gradient_mean > 10.0
    assert metrics.gradient_p95 > 100.0
    assert metrics.tenengrad_mean > 100.0
    assert metrics.laplacian_variance > 100.0
    assert metrics.edge_density > 0.0
    assert metrics.horizontal_gradient_mean > metrics.vertical_gradient_mean


def test_vision_metrics_reports_colourfulness_and_saturation() -> None:
    pixels = bytes([255, 0, 0] * 64)
    metrics = vision_metrics(pixels, 8, 8)
    assert metrics.colorfulness > 10.0
    assert metrics.saturation_mean == pytest.approx(1.0, abs=0.001)


@pytest.mark.parametrize(
    ("pixels", "width", "height"),
    [(b"", 4, 4), (bytes([10, 20]), 1, 1), (bytes([1, 2, 3]), 2, 2), (b"abc", 0, 4)],
)
def test_vision_metrics_rejects_invalid_input(
    pixels: bytes, width: int, height: int
) -> None:
    with pytest.raises(ValueError):
        vision_metrics(pixels, width, height)
