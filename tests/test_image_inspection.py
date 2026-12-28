from io import BytesIO

import pytest
from PIL import Image

from nailscope.services.image_inspection import ImageInspectionError, ImageInspector


def create_image(image_format: str, size: tuple[int, int]) -> bytes:
    image = Image.new("RGB", size, color=(120, 90, 70))
    buffer = BytesIO()
    image.save(buffer, format=image_format)
    return buffer.getvalue()


def test_accepts_a_supported_image() -> None:
    inspector = ImageInspector(max_pixels=2_000_000, minimum_edge=256)
    result = inspector.inspect(create_image("JPEG", (640, 640)))
    assert result.width == 640
    assert result.height == 640
    assert result.image_format == "JPEG"
    assert result.quality_gate == "basic_checks_passed"


def test_flags_small_images_without_claiming_clinical_quality() -> None:
    inspector = ImageInspector(max_pixels=2_000_000, minimum_edge=512)
    result = inspector.inspect(create_image("PNG", (320, 320)))
    assert result.quality_gate == "recapture_recommended"


def test_rejects_unreadable_content() -> None:
    inspector = ImageInspector(max_pixels=2_000_000, minimum_edge=256)
    with pytest.raises(ImageInspectionError):
        inspector.inspect(b"not an image")


def test_rejects_excessive_pixel_count() -> None:
    inspector = ImageInspector(max_pixels=100_000, minimum_edge=16)
    with pytest.raises(ImageInspectionError):
        inspector.inspect(create_image("PNG", (400, 400)))
