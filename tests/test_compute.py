import pytest

from scope_backend.compute import luminance_statistics


def test_uniform_white_pixels_have_zero_variance() -> None:
    mean, variance = luminance_statistics(bytes([255, 255, 255, 255, 255, 255]))
    assert mean == pytest.approx(255.0)
    assert variance == pytest.approx(0.0)


def test_rejects_incomplete_rgb_triplets() -> None:
    with pytest.raises(ValueError):
        luminance_statistics(bytes([10, 20]))
