from io import BytesIO

import pytest
from PIL import Image

from scope_backend.services.image_inspection import ImageInspectionError, ImageInspector


def encode_image(
    image_format: str,
    size: tuple[int, int] = (128, 128),
    colour: tuple[int, int, int] = (120, 120, 120),
) -> bytes:
    output = BytesIO()
    Image.new("RGB", size, colour).save(output, format=image_format)
    return output.getvalue()


def encode_checkerboard(size: int = 256) -> bytes:
    image = Image.new("RGB", (size, size), (0, 0, 0))
    pixels = image.load()
    assert pixels is not None
    cell = 16
    for y in range(size):
        for x in range(size):
            value = 235 if ((x // cell) + (y // cell)) % 2 == 0 else 20
            pixels[x, y] = (value, value, value)
    output = BytesIO()
    image.save(output, format="PNG")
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
    assert "blurry" in inspection.quality_signals
    assert "flat_texture" in inspection.quality_signals
    assert inspection.quality_gate == "recapture_recommended"
    assert len(inspection.perceptual_hash) == 16
    assert inspection.analysis_version == "cv-2"
    assert inspection.quality_score < 100.0


def test_sharp_checkerboard_passes_capture_checks() -> None:
    inspection = ImageInspector(max_pixels=200_000, minimum_edge=64).inspect(
        encode_checkerboard()
    )
    assert inspection.width == 256
    assert inspection.height == 256
    assert inspection.sharpness_laplacian > 20.0
    assert inspection.edge_density > 0.0
    assert inspection.colorfulness == pytest.approx(0.0, abs=0.5)
    assert inspection.quality_gate == "basic_checks_passed"
    assert inspection.quality_score == pytest.approx(100.0)
    assert "low_contrast" not in inspection.quality_signals


def test_sharp_image_has_higher_focus_than_uniform_image() -> None:
    inspector = ImageInspector(max_pixels=200_000, minimum_edge=64)
    uniform = inspector.inspect(encode_image("PNG", size=(256, 256)))
    sharp = inspector.inspect(encode_checkerboard())
    assert sharp.sharpness_laplacian > uniform.sharpness_laplacian
    assert sharp.edge_strength_mean > uniform.edge_strength_mean


def test_rejects_empty_payload() -> None:
    with pytest.raises(ImageInspectionError, match="empty"):
        ImageInspector(max_pixels=20_000, minimum_edge=64).inspect(b"")


def test_rejects_unsupported_format() -> None:
    with pytest.raises(ImageInspectionError, match="Only JPEG"):
        ImageInspector(max_pixels=20_000, minimum_edge=64).inspect(
            encode_image("GIF")
        )


def test_rejects_spoofed_signature_payload() -> None:
    with pytest.raises(ImageInspectionError, match="safe, readable image"):
        ImageInspector(max_pixels=20_000, minimum_edge=64).inspect(
            b"\x89PNG\r\n\x1a\n" + b"not-an-image"
        )


def test_rejects_images_above_decoded_pixel_limit() -> None:
    with pytest.raises(ImageInspectionError, match="pixel limit"):
        ImageInspector(max_pixels=10_000, minimum_edge=64).inspect(
            encode_image("PNG")
        )


def test_rejects_multi_frame_webp() -> None:
    frames = [
        Image.new("RGB", (64, 64), (20, 30, 40)),
        Image.new("RGB", (64, 64), (200, 30, 40)),
    ]
    output = BytesIO()
    frames[0].save(
        output,
        format="WEBP",
        save_all=True,
        append_images=frames[1:],
        duration=100,
    )
    with pytest.raises(ImageInspectionError, match="multi-frame"):
        ImageInspector(max_pixels=20_000, minimum_edge=32).inspect(output.getvalue())
