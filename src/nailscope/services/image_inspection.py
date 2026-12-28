from dataclasses import dataclass
from io import BytesIO
import warnings

from PIL import Image, UnidentifiedImageError


class ImageInspectionError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class ImageInspection:
    width: int
    height: int
    image_format: str
    quality_gate: str


class ImageInspector:
    allowed_formats = frozenset({"JPEG", "PNG", "WEBP"})

    def __init__(self, max_pixels: int, minimum_edge: int) -> None:
        self.max_pixels = max_pixels
        self.minimum_edge = minimum_edge

    def inspect(self, content: bytes) -> ImageInspection:
        if not content:
            raise ImageInspectionError("The uploaded file is empty.")

        try:
            with warnings.catch_warnings():
                warnings.simplefilter("error", Image.DecompressionBombWarning)
                with Image.open(BytesIO(content)) as image:
                    image_format = image.format
                    width, height = image.size
                    frame_count = getattr(image, "n_frames", 1)
                    image.verify()
        except (
            UnidentifiedImageError,
            OSError,
            SyntaxError,
            Image.DecompressionBombError,
            Image.DecompressionBombWarning,
        ) as exc:
            raise ImageInspectionError("The file is not a safe, readable image.") from exc

        if image_format not in self.allowed_formats:
            raise ImageInspectionError("Only JPEG, PNG, and WebP images are accepted.")
        if frame_count != 1:
            raise ImageInspectionError("Animated and multi-frame images are not accepted.")
        if width <= 0 or height <= 0:
            raise ImageInspectionError("The image dimensions are invalid.")
        if width * height > self.max_pixels:
            raise ImageInspectionError("The image exceeds the configured pixel limit.")

        gate = (
            "basic_checks_passed"
            if min(width, height) >= self.minimum_edge
            else "recapture_recommended"
        )
        return ImageInspection(
            width=width,
            height=height,
            image_format=image_format,
            quality_gate=gate,
        )
