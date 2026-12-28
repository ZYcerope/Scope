import math
import os

import pytest

from scope_backend.compute import (
    blood_engine,
    color_report,
    contrast_report,
    exposure_report,
    focus_report,
    grid_report,
    histogram_report,
    noise_report,
    orientation_report,
    quadrant_report,
    specialist_report,
    tone_report,
    uniformity_report,
)
from scope_backend.compute import blood_fallback

_WIDTH = 16
_HEIGHT = 16


def _striped_rgb() -> bytes:
    data = bytearray()
    for _ in range(_HEIGHT):
        for x in range(_WIDTH):
            if x >= _WIDTH // 2:
                data.extend((240, 200, 30))
            else:
                data.extend((20, 40, 180))
    return bytes(data)


def test_uniform_mid_gray_exposure_report() -> None:
    report = exposure_report(bytes([128, 128, 128] * 100))
    assert report.shadow_clip_ratio == 0.0
    assert report.highlight_clip_ratio == 0.0
    assert report.entropy_bits == pytest.approx(0.0, abs=1e-9)
    assert report.median_luminance == pytest.approx(128 / 255, abs=0.01)
    assert report.p05_luminance == pytest.approx(128 / 255, abs=0.01)
    assert report.p95_luminance == pytest.approx(128 / 255, abs=0.01)
    assert report.dynamic_range == pytest.approx(0.0, abs=0.01)


def test_black_and_white_split_reports_clipping_and_range() -> None:
    pixels = bytes([0, 0, 0] * 150 + [255, 255, 255] * 150)
    report = exposure_report(pixels)
    assert report.shadow_clip_ratio == pytest.approx(0.5, abs=1e-6)
    assert report.highlight_clip_ratio == pytest.approx(0.5, abs=1e-6)
    assert report.entropy_bits == pytest.approx(1.0, abs=1e-6)
    assert report.p05_luminance == pytest.approx(0.0, abs=0.01)
    assert report.p95_luminance == pytest.approx(1.0, abs=0.01)
    assert report.dynamic_range == pytest.approx(1.0, abs=0.02)


def test_gradient_strip_has_positive_entropy_and_p05() -> None:
    pixels = bytes(
        value
        for index in range(256 * 4)
        for value in (index % 256, index % 256, index % 256)
    )
    report = exposure_report(pixels)
    assert report.entropy_bits == pytest.approx(math.log2(256), abs=0.01)
    assert report.shadow_clip_ratio > 0.0
    assert report.highlight_clip_ratio > 0.0
    assert report.p05_luminance < report.median_luminance < report.p95_luminance


@pytest.mark.parametrize("pixels", [b"", bytes([10, 20]), bytes([10, 20, 30, 40])])
def test_rejects_invalid_rgb_input(pixels: bytes) -> None:
    with pytest.raises(ValueError):
        exposure_report(pixels)


def test_reports_engine_name_or_fallback() -> None:
    engine = blood_engine()
    if os.environ.get("SCOPE_BLOOD_LIBRARY"):
        assert engine == "blood"
    else:
        assert engine in {"blood", "python_fallback"}


def test_tone_and_histogram_reports_agree_with_definition() -> None:
    pixels = bytes([0, 0, 0] * 128 + [255, 255, 255] * 128)
    tone = tone_report(pixels)
    assert tone.mean == pytest.approx(127.5, abs=1.0)
    assert tone.stddev == pytest.approx(127.5, abs=1.0)
    assert tone.skewness == pytest.approx(0.0, abs=0.05)
    histogram = histogram_report(pixels)
    assert len(histogram.bins) == 32
    assert sum(histogram.bins) == pytest.approx(1.0, abs=1e-6)
    assert histogram.entropy_bits == pytest.approx(1.0, abs=0.01)
    assert histogram.dominant_bin in {0, 31}


def test_colour_and_contrast_reports_on_striped_input() -> None:
    pixels = _striped_rgb()
    colour = color_report(pixels)
    assert colour.colorfulness > 10.0
    assert colour.chromatic_ratio > 0.9
    contrast = contrast_report(pixels)
    assert contrast.red_mean == pytest.approx(130.0, abs=1.0)
    assert contrast.green_mean == pytest.approx(120.0, abs=1.0)
    assert contrast.blue_mean == pytest.approx(105.0, abs=1.0)


def test_spatial_reports_on_striped_input() -> None:
    pixels = _striped_rgb()
    quadrant = quadrant_report(pixels, _WIDTH, _HEIGHT)
    assert quadrant.balance < 1.0
    assert abs(quadrant.horizontal_imbalance) > 0.1
    focus = focus_report(pixels, _WIDTH, _HEIGHT)
    assert focus.gradient_mean > 10.0
    assert focus.laplacian_variance > 100.0
    assert focus.edge_density > 0.0
    noise = noise_report(pixels, _WIDTH, _HEIGHT)
    assert noise.noise_sigma > 1.0
    orientation = orientation_report(pixels, _WIDTH, _HEIGHT)
    assert sum(orientation.bins) == pytest.approx(1.0, abs=1e-6)
    uniformity = uniformity_report(pixels, _WIDTH, _HEIGHT)
    assert uniformity.block_count == 4
    grid = grid_report(pixels, _WIDTH, _HEIGHT)
    assert len(grid.cells) == 16
    assert grid.cells[0] < grid.cells[3]


def test_specialist_report_combines_all_kernels() -> None:
    report = specialist_report(_striped_rgb(), _WIDTH, _HEIGHT)
    assert report.focus.gradient_mean > 0.0
    assert report.quadrant.balance < 1.0
    assert len(report.histogram.bins) == 32
    assert len(report.grid.cells) == 16


def test_python_fallback_matches_kernel_definitions() -> None:
    pixels = _striped_rgb()
    exposure = blood_fallback.exposure_report(pixels)
    assert 0.0 <= exposure.shadow_clip_ratio <= 1.0
    fallback_quadrant = blood_fallback.quadrant_report(pixels, _WIDTH, _HEIGHT)
    fallback_focus = blood_fallback.focus_report(pixels, _WIDTH, _HEIGHT)
    fallback_noise = blood_fallback.noise_report(pixels, _WIDTH, _HEIGHT)
    fallback_uniformity = blood_fallback.uniformity_report(pixels, _WIDTH, _HEIGHT)
    fallback_grid = blood_fallback.grid_report(pixels, _WIDTH, _HEIGHT)
    assert fallback_quadrant.balance < 1.0
    assert fallback_focus.gradient_mean > 10.0
    assert fallback_noise.noise_sigma > 1.0
    assert fallback_uniformity.block_count == 4
    assert len(fallback_grid.cells) == 16
    if blood_engine() == "blood":
        assert quadrant_report(pixels, _WIDTH, _HEIGHT).balance == pytest.approx(
            fallback_quadrant.balance, abs=0.001
        )
        assert focus_report(pixels, _WIDTH, _HEIGHT).laplacian_variance == pytest.approx(
            fallback_focus.laplacian_variance, rel=0.05, abs=1.0
        )
        assert noise_report(pixels, _WIDTH, _HEIGHT).noise_sigma == pytest.approx(
            fallback_noise.noise_sigma, rel=0.05, abs=0.1
        )
        assert uniformity_report(pixels, _WIDTH, _HEIGHT).flat_block_ratio == pytest.approx(
            fallback_uniformity.flat_block_ratio, abs=0.001
        )
        assert grid_report(pixels, _WIDTH, _HEIGHT).cells == pytest.approx(
            fallback_grid.cells, abs=0.001
        )


@pytest.mark.parametrize("kernel", ["quadrant", "focus", "noise", "orientation", "uniformity"])
def test_spatial_kernels_validate_dimensions(kernel: str) -> None:
    pixels = _striped_rgb()
    with pytest.raises(ValueError):
        if kernel == "quadrant":
            quadrant_report(pixels, 0, _HEIGHT)
        elif kernel == "focus":
            focus_report(pixels, _WIDTH, 2)
        elif kernel == "noise":
            noise_report(pixels, _WIDTH, 2)
        elif kernel == "orientation":
            orientation_report(pixels, _WIDTH, 2)
        else:
            uniformity_report(pixels, _WIDTH, 4)
