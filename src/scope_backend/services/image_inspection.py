from dataclasses import dataclass
from io import BytesIO
import warnings

from PIL import Image, ImageFilter, ImageOps, ImageStat, UnidentifiedImageError


class ImageInspectionError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class ImageInspection:
    width: int
    height: int
    image_format: str
    brightness_mean: float
    contrast_stddev: float
    edge_strength_mean: float
    quality_signals: tuple[str, ...]
    quality_gate: str


class ImageInspector:
    allowed_formats = frozenset({"JPEG", "PNG", "WEBP"})
    thumbnail_size = (1024, 1024)

    def __init__(self, max_pixels: int, minimum_edge: int) -> None:
        self.max_pixels = max_pixels
        self.minimum_edge = minimum_edge

    def inspect(self, content: bytes) -> ImageInspection:
        if not content:
            raise ImageInspectionError("The uploaded file is empty.")

        try:
            with warnings.catch_warnings():
                warnings.simplefilter("error", Image.DecompressionBombWarning)
                with Image.open(BytesIO(content)) as source:
                    image_format = source.format
                    source_width, source_height = source.size
                    frame_count = getattr(source, "n_frames", 1)
                    if image_format not in self.allowed_formats:
                        raise ImageInspectionError(
                            "Only JPEG, PNG, and WebP images are accepted."
                        )
                    if frame_count != 1:
                        raise ImageInspectionError(
                            "Animated and multi-frame images are not accepted."
                        )
                    if source_width <= 0 or source_height <= 0:
                        raise ImageInspectionError("The image dimensions are invalid.")
                    if source_width * source_height > self.max_pixels:
                        raise ImageInspectionError(
                            "The image exceeds the configured pixel limit."
                        )
                    source.verify()

                with Image.open(BytesIO(content)) as source:
                    source.load()
                    normalized = ImageOps.exif_transpose(source).convert("RGB")
                    width, height = normalized.size
                    normalized.thumbnail(self.thumbnail_size)
                    grayscale = normalized.convert("L")
                    image_statistics = ImageStat.Stat(grayscale)
                    edge_statistics = ImageStat.Stat(grayscale.filter(ImageFilter.FIND_EDGES))
        except ImageInspectionError:
            raise
        except (
            UnidentifiedImageError,
            OSError,
            SyntaxError,
            Image.DecompressionBombError,
            Image.DecompressionBombWarning,
        ) as exc:
            raise ImageInspectionError("The file is not a safe, readable image.") from exc

        brightness_mean = float(image_statistics.mean[0])
        contrast_stddev = float(image_statistics.stddev[0])
        edge_strength_mean = float(edge_statistics.mean[0])
        signals: list[str] = []

        if min(width, height) < self.minimum_edge:
            signals.append("low_resolution")
        if brightness_mean < 25:
            signals.append("underexposed")
        if brightness_mean > 230:
            signals.append("overexposed")
        if contrast_stddev < 12:
            signals.append("low_contrast")

        return ImageInspection(
            width=width,
            height=height,
            image_format=image_format or "UNKNOWN",
            brightness_mean=round(brightness_mean, 3),
            contrast_stddev=round(contrast_stddev, 3),
            edge_strength_mean=round(edge_strength_mean, 3),
            quality_signals=tuple(signals),
            quality_gate="recapture_recommended" if signals else "basic_checks_passed",
        )
