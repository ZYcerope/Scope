import math
import os

import pytest

from scope_backend.compute import blood_engine, exposure_report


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
