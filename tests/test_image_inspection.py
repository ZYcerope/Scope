from io import BytesIO

import pytest
from PIL import Image

from scope_backend.services.image_inspection import ImageInspectionError, ImageInspector


def encode_image(image_format: str, size: tuple[int, int] = (128, 128)) -> bytes:
    output = BytesIO()
    Image.new("RGB", size, (120, 120, 120)).save(output, format=image_format)
    return output.getvalue()


def test_inspects_supported_image_and_returns_technical_signals() -> None:
    inspection = ImageInspector(max_pixels=20_000, minimum_edge=64).inspect(
        encode_image("PNG")
    )
    assert inspection.image_format == "PNG"
    assert inspection.width == 128
    assert inspection.height == 128
    assert inspection.brightness_mean == pytest.approx(120.0, abs=1.0)
    assert "low_contrast" in inspection.quality_signals


def test_rejects_empty_payload() -> None:
    with pytest.raises(ImageInspectionError, match="empty"):
        ImageInspector(max_pixels=20_000, minimum_edge=64).inspect(b"")


def test_rejects_unsupported_format() -> None:
    with pytest.raises(ImageInspectionError, match="Only JPEG"):
        ImageInspector(max_pixels=20_000, minimum_edge=64).inspect(
            encode_image("GIF")
        )


def test_rejects_images_above_decoded_pixel_limit() -> None:
    with pytest.raises(ImageInspectionError, match="pixel limit"):
        ImageInspector(max_pixels=10_000, minimum_edge=64).inspect(
            encode_image("PNG")
        )
