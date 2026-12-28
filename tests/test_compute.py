import pytest

from scope_backend.compute import luminance_statistics


def test_uniform_white_pixels_have_zero_variance() -> None:
    mean, variance = luminance_statistics(bytes([255, 255, 255, 255, 255, 255]))
    assert mean == pytest.approx(255.0)
    assert variance == pytest.approx(0.0)


def test_black_and_white_pixels_have_expected_statistics() -> None:
    mean, variance = luminance_statistics(bytes([0, 0, 0, 255, 255, 255]))
    assert mean == pytest.approx(127.5)
    assert variance == pytest.approx(16256.25)


def test_accepts_bytes_like_and_sequence_inputs() -> None:
    expected = luminance_statistics(bytes([10, 20, 30, 40, 50, 60]))
    assert luminance_statistics(bytearray([10, 20, 30, 40, 50, 60])) == pytest.approx(expected)
    assert luminance_statistics(memoryview(bytes([10, 20, 30, 40, 50, 60]))) == pytest.approx(
        expected
    )
    assert luminance_statistics([10, 20, 30, 40, 50, 60]) == pytest.approx(expected)


@pytest.mark.parametrize("pixels", [b"", bytes([10, 20]), [0, 256, 10]])
def test_rejects_invalid_rgb_inputs(pixels: bytes | list[int]) -> None:
    with pytest.raises(ValueError):
        luminance_statistics(pixels)
