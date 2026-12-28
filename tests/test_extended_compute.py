import pytest

from scope_backend.compute import (
    extended_metrics,
    hash_hamming_distance,
    native_capabilities,
    perceptual_hash_native,
)


def _structured_rgb(width: int = 32, height: int = 24) -> bytes:
    data = bytearray()
    for y in range(height):
        for x in range(width):
            if (x // 4 + y // 4) % 2 == 0:
                data.extend((240, 220, 30))
            else:
                data.extend((20, 60, 190))
    return bytes(data)


def test_extended_metrics_reports_texture_noise_and_hashes() -> None:
    pixels = _structured_rgb()
    metrics = extended_metrics(pixels, 32, 24)
    assert metrics.noise_sigma >= 0.0
    assert metrics.blockiness > 0.0
    assert 0.0 <= metrics.lbp_uniformity <= 1.0
    assert metrics.glcm_energy > 0.0
    assert metrics.glcm_contrast > 0.0
    assert metrics.chromatic_ratio == pytest.approx(1.0, abs=0.1)
    assert len(metrics.dhash) == 16
    assert len(metrics.ahash) == 16
    assert metrics.as_mapping()["dhash"] == metrics.dhash


def test_uniform_image_has_zero_noise_and_zero_hashes() -> None:
    pixels = bytes([120, 120, 120] * (16 * 16))
    metrics = extended_metrics(pixels, 16, 16)
    assert metrics.noise_sigma == pytest.approx(0.0, abs=0.001)
    assert metrics.luminance_skewness == pytest.approx(0.0, abs=0.001)
    assert metrics.dhash == "0000000000000000"
    assert metrics.ahash == "ffffffffffffffff"
    assert metrics.hue_entropy == pytest.approx(0.0, abs=0.001)


def test_native_and_python_extended_metrics_agree() -> None:
    from scope_backend.compute.fallback import python_extended_metrics

    pixels = _structured_rgb()
    native = extended_metrics(pixels, 32, 24)
    values, dhash, ahash = python_extended_metrics(pixels, 32, 24)
    assert len(values) == 22
    assert native.blockiness == pytest.approx(values[8], rel=0.02, abs=0.02)
    assert native.corner_ratio == pytest.approx(values[9], rel=0.05, abs=0.01)
    assert native.lbp_entropy == pytest.approx(values[13], rel=0.02, abs=0.02)
    assert native.laplacian_energy == pytest.approx(values[18], rel=0.02, abs=0.05)
    assert native.chromatic_ratio == pytest.approx(values[19], rel=0.02, abs=0.02)
    assert native.coarse_entropy == pytest.approx(values[21], rel=0.02, abs=0.02)
    assert native.dhash == dhash
    assert native.ahash == ahash


def test_native_perceptual_hash_modes_match() -> None:
    pixels = _structured_rgb()
    dhash = perceptual_hash_native(pixels, 32, 24)
    assert dhash == extended_metrics(pixels, 32, 24).dhash
    assert hash_hamming_distance(dhash, dhash) == 0
    assert hash_hamming_distance("0000000000000000", "ffffffffffffffff") == 64


def test_native_capabilities_are_reported() -> None:
    capabilities = native_capabilities()
    assert "vision_metrics" in capabilities
    if extended_metrics is not None:
        assert isinstance(capabilities, tuple)
