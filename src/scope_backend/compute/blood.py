from __future__ import annotations

import ctypes
import math
import os
from collections.abc import Callable
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import cast

from scope_backend.compute import blood_fallback
from scope_backend.compute.blood_kernels import (
    ColorReport,
    ContrastReport,
    ExposureReport,
    FocusReport,
    GridReport,
    HistogramReport,
    NoiseReport,
    OrientationReport,
    QuadrantReport,
    SpecialistReport,
    ToneReport,
    UniformityReport,
)

_LIBRARY_NAMES = ("libscope_blood.so", "libscope_blood.dylib", "scope_blood.dll")
_TRAP_MESSAGE_LIMIT = 200
_OUTPUT_SLOT_LIMIT = 64

BLOOD_KERNELS = (
    "scope_blood_exposure_report",
    "scope_blood_tone_report",
    "scope_blood_color_report",
    "scope_blood_histogram_report",
    "scope_blood_contrast_report",
    "scope_blood_quadrant_report",
    "scope_blood_focus_report",
    "scope_blood_noise_report",
    "scope_blood_orientation_report",
    "scope_blood_uniformity_report",
    "scope_blood_grid_report",
)

_DIMENSION_KERNELS = frozenset(
    {
        "scope_blood_quadrant_report",
        "scope_blood_focus_report",
        "scope_blood_noise_report",
        "scope_blood_orientation_report",
        "scope_blood_uniformity_report",
        "scope_blood_grid_report",
    }
)

_DoubleArray = ctypes.Array[ctypes.c_double]
_PlainCall = Callable[[bytes, int, _DoubleArray, int], int]
_DimensionCall = Callable[[bytes, int, int, int, _DoubleArray, int], int]


@dataclass(frozen=True, slots=True)
class BloodRuntimeInfo:
    library_path: str
    kernel_count: int


class _BloodRuntime:
    def __init__(self, library: ctypes.CDLL, library_path: Path) -> None:
        raw_report = getattr(library, _first_kernel())
        self._report = raw_report
        self.library_path = library_path
        self._enter = self._bind_enter(library)
        self._leave = self._bind_leave(library)
        self._trap_code = self._bind_trap_code(library)
        self._trap_message = self._bind_trap_message(library)
        self._kernels = self._bind_kernels(library)

    @staticmethod
    def _bind_enter(library: ctypes.CDLL) -> Callable[[], int]:
        raw = library.blood_thread_enter
        raw.argtypes = []
        raw.restype = ctypes.c_int32
        return cast(Callable[[], int], raw)

    @staticmethod
    def _bind_leave(library: ctypes.CDLL) -> Callable[[], None]:
        raw = library.blood_thread_leave
        raw.argtypes = []
        raw.restype = None
        return cast(Callable[[], None], raw)

    @staticmethod
    def _bind_trap_code(library: ctypes.CDLL) -> Callable[[], int]:
        raw = library.blood_last_trap_code
        raw.argtypes = []
        raw.restype = ctypes.c_int32
        return cast(Callable[[], int], raw)

    @staticmethod
    def _bind_trap_message(library: ctypes.CDLL) -> Callable[[], bytes | None]:
        raw = library.blood_last_trap_msg
        raw.argtypes = []
        raw.restype = ctypes.c_char_p
        return cast(Callable[[], bytes | None], raw)

    def _bind_kernels(self, library: ctypes.CDLL) -> dict[str, object]:
        kernels: dict[str, object] = {}
        for name in BLOOD_KERNELS:
            raw = getattr(library, name)
            if name in _DIMENSION_KERNELS:
                raw.argtypes = [
                    ctypes.c_char_p,
                    ctypes.c_size_t,
                    ctypes.c_uint32,
                    ctypes.c_uint32,
                    ctypes.POINTER(ctypes.c_double),
                    ctypes.c_size_t,
                ]
                raw.restype = ctypes.c_int32
                kernels[name] = cast(_DimensionCall, raw)
            else:
                raw.argtypes = [
                    ctypes.c_char_p,
                    ctypes.c_size_t,
                    ctypes.POINTER(ctypes.c_double),
                    ctypes.c_size_t,
                ]
                raw.restype = ctypes.c_int32
                kernels[name] = cast(_PlainCall, raw)
        return kernels

    @property
    def kernel_count(self) -> int:
        return len(self._kernels)

    def invoke(
        self,
        name: str,
        rgb: bytes,
        slots: int,
        width: int | None = None,
        height: int | None = None,
    ) -> tuple[float, ...]:
        if self._enter() != 0:
            raise RuntimeError("The Blood runtime could not attach to this thread.")
        try:
            output = (ctypes.c_double * slots)()
            function = self._kernels[name]
            if width is not None and height is not None:
                code = cast(_DimensionCall, function)(rgb, len(rgb), width, height, output, slots)
            else:
                code = cast(_PlainCall, function)(rgb, len(rgb), output, slots)
            if code == 0 and self._trap_code() != 0:
                raise RuntimeError(self.trap_description())
            if code != 0:
                raise RuntimeError(f"The Blood kernel {name} returned code {code}.")
            values = tuple(float(output[index]) for index in range(slots))
            if not all(math.isfinite(value) for value in values):
                raise RuntimeError(f"The Blood kernel {name} returned a non-finite value.")
            return values
        finally:
            self._leave()

    def trap_description(self) -> str:
        message = self._trap_message()
        if not message:
            return "The Blood kernel trapped without a message."
        return message.decode("utf-8", errors="replace")[:_TRAP_MESSAGE_LIMIT]


def _first_kernel() -> str:
    return BLOOD_KERNELS[0]


def _candidate_libraries() -> tuple[Path, ...]:
    candidates: list[Path] = []
    override = os.environ.get("SCOPE_BLOOD_LIBRARY", "").strip()
    if override:
        candidates.append(Path(override))

    module_path = Path(__file__).resolve()
    package_roots = (module_path.parents[2], Path.cwd() / "blood", module_path.parents[2] / "blood")
    for root in package_roots:
        candidates.extend(root / name for name in _LIBRARY_NAMES)
    return tuple(candidates)


@lru_cache(maxsize=1)
def _load_runtime() -> _BloodRuntime | None:
    for candidate in _candidate_libraries():
        if not candidate.is_file():
            continue
        try:
            library = ctypes.CDLL(str(candidate))
            return _BloodRuntime(library, candidate)
        except (OSError, AttributeError):
            continue
    return None


def blood_engine() -> str:
    return "blood" if _load_runtime() is not None else "python_fallback"


def blood_runtime_info() -> BloodRuntimeInfo | None:
    runtime = _load_runtime()
    if runtime is None:
        return None
    return BloodRuntimeInfo(
        library_path=str(runtime.library_path), kernel_count=runtime.kernel_count
    )


def _validate_rgb(rgb_pixels: bytes | bytearray | memoryview) -> bytes:
    try:
        rgb = bytes(rgb_pixels)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError("RGB input must contain byte-compatible channel values.") from exc
    if not rgb or len(rgb) % 3 != 0:
        raise ValueError("RGB input must contain complete, non-empty pixel triplets.")
    return rgb


def _validate_dimensions(rgb: bytes, width: int, height: int, minimum: int) -> None:
    if width < minimum or height < minimum:
        raise ValueError(f"Image width and height must be at least {minimum} pixels.")
    if len(rgb) != width * height * 3:
        raise ValueError("RGB input length must equal width * height * 3.")


def _invoke(
    name: str,
    rgb_pixels: bytes | bytearray | memoryview,
    slots: int,
    width: int | None = None,
    height: int | None = None,
) -> tuple[float, ...] | None:
    rgb = _validate_rgb(rgb_pixels)
    runtime = _load_runtime()
    if runtime is None:
        return None
    try:
        values = runtime.invoke(name, rgb, slots, width, height)
    except (RuntimeError, OSError):
        return None
    if len(values) != slots:
        return None
    return values


def exposure_report(rgb_pixels: bytes | bytearray | memoryview) -> ExposureReport:
    rgb = _validate_rgb(rgb_pixels)
    values = _invoke("scope_blood_exposure_report", rgb, 6)
    if values is None:
        return blood_fallback.exposure_report(rgb)
    return ExposureReport(
        shadow_clip_ratio=min(max(values[0], 0.0), 1.0),
        highlight_clip_ratio=min(max(values[1], 0.0), 1.0),
        entropy_bits=max(values[2], 0.0),
        median_luminance=min(max(values[3], 0.0), 1.0),
        p05_luminance=min(max(values[4], 0.0), 1.0),
        p95_luminance=min(max(values[5], 0.0), 1.0),
    )


def tone_report(rgb_pixels: bytes | bytearray | memoryview) -> ToneReport:
    rgb = _validate_rgb(rgb_pixels)
    values = _invoke("scope_blood_tone_report", rgb, 10)
    if values is None:
        return blood_fallback.tone_report(rgb)
    return ToneReport(
        mean=values[0],
        stddev=max(values[1], 0.0),
        skewness=values[2],
        kurtosis=values[3],
        minimum=min(max(values[4], 0.0), 255.0),
        maximum=min(max(values[5], 0.0), 255.0),
        p10=min(max(values[6], 0.0), 1.0),
        p25=min(max(values[7], 0.0), 1.0),
        p75=min(max(values[8], 0.0), 1.0),
        p90=min(max(values[9], 0.0), 1.0),
    )


def color_report(rgb_pixels: bytes | bytearray | memoryview) -> ColorReport:
    rgb = _validate_rgb(rgb_pixels)
    values = _invoke("scope_blood_color_report", rgb, 8)
    if values is None:
        return blood_fallback.color_report(rgb)
    return ColorReport(
        saturation_mean=min(max(values[0], 0.0), 1.0),
        saturation_stddev=max(values[1], 0.0),
        red_green_mean=values[2],
        red_green_variance=max(values[3], 0.0),
        yellow_blue_mean=values[4],
        yellow_blue_variance=max(values[5], 0.0),
        colorfulness=max(values[6], 0.0),
        chromatic_ratio=min(max(values[7], 0.0), 1.0),
    )


def histogram_report(rgb_pixels: bytes | bytearray | memoryview) -> HistogramReport:
    rgb = _validate_rgb(rgb_pixels)
    values = _invoke("scope_blood_histogram_report", rgb, 36)
    if values is None:
        return blood_fallback.histogram_report(rgb)
    bins = tuple(min(max(values[index], 0.0), 1.0) for index in range(32))
    return HistogramReport(
        bins=bins,
        mean=values[32],
        stddev=max(values[33], 0.0),
        entropy_bits=max(values[34], 0.0),
        dominant_bin=min(max(int(round(values[35])), 0), 31),
    )


def contrast_report(rgb_pixels: bytes | bytearray | memoryview) -> ContrastReport:
    rgb = _validate_rgb(rgb_pixels)
    values = _invoke("scope_blood_contrast_report", rgb, 14)
    if values is None:
        return blood_fallback.contrast_report(rgb)
    return ContrastReport(
        red_mean=values[0],
        green_mean=values[1],
        blue_mean=values[2],
        red_stddev=max(values[3], 0.0),
        green_stddev=max(values[4], 0.0),
        blue_stddev=max(values[5], 0.0),
        red_shadow_ratio=min(max(values[6], 0.0), 1.0),
        green_shadow_ratio=min(max(values[7], 0.0), 1.0),
        blue_shadow_ratio=min(max(values[8], 0.0), 1.0),
        red_highlight_ratio=min(max(values[9], 0.0), 1.0),
        green_highlight_ratio=min(max(values[10], 0.0), 1.0),
        blue_highlight_ratio=min(max(values[11], 0.0), 1.0),
        shadow_clip_ratio=min(max(values[12], 0.0), 1.0),
        highlight_clip_ratio=min(max(values[13], 0.0), 1.0),
    )


def quadrant_report(
    rgb_pixels: bytes | bytearray | memoryview,
    width: int,
    height: int,
) -> QuadrantReport:
    rgb = _validate_rgb(rgb_pixels)
    _validate_dimensions(rgb, width, height, 2)
    values = _invoke("scope_blood_quadrant_report", rgb, 7, width, height)
    if values is None:
        return blood_fallback.quadrant_report(rgb, width, height)
    return QuadrantReport(
        quadrants=(
            min(max(values[0], 0.0), 1.0),
            min(max(values[1], 0.0), 1.0),
            min(max(values[2], 0.0), 1.0),
            min(max(values[3], 0.0), 1.0),
        ),
        balance=min(max(values[4], 0.0), 1.0),
        vertical_imbalance=values[5],
        horizontal_imbalance=values[6],
    )


def focus_report(
    rgb_pixels: bytes | bytearray | memoryview,
    width: int,
    height: int,
) -> FocusReport:
    rgb = _validate_rgb(rgb_pixels)
    _validate_dimensions(rgb, width, height, 3)
    values = _invoke("scope_blood_focus_report", rgb, 6, width, height)
    if values is None:
        return blood_fallback.focus_report(rgb, width, height)
    return FocusReport(
        gradient_mean=max(values[0], 0.0),
        tenengrad_mean=max(values[1], 0.0),
        laplacian_variance=max(values[2], 0.0),
        edge_density=min(max(values[3], 0.0), 1.0),
        strong_edge_density=min(max(values[4], 0.0), 1.0),
        laplacian_mean_abs=max(values[5], 0.0),
    )


def noise_report(
    rgb_pixels: bytes | bytearray | memoryview,
    width: int,
    height: int,
) -> NoiseReport:
    rgb = _validate_rgb(rgb_pixels)
    _validate_dimensions(rgb, width, height, 3)
    values = _invoke("scope_blood_noise_report", rgb, 5, width, height)
    if values is None:
        return blood_fallback.noise_report(rgb, width, height)
    return NoiseReport(
        residual_mean_abs=max(values[0], 0.0),
        residual_stddev=max(values[1], 0.0),
        noise_sigma=max(values[2], 0.0),
        quiet_ratio=min(max(values[3], 0.0), 1.0),
        busy_ratio=min(max(values[4], 0.0), 1.0),
    )


def orientation_report(
    rgb_pixels: bytes | bytearray | memoryview,
    width: int,
    height: int,
) -> OrientationReport:
    rgb = _validate_rgb(rgb_pixels)
    _validate_dimensions(rgb, width, height, 3)
    values = _invoke("scope_blood_orientation_report", rgb, 9, width, height)
    if values is None:
        return blood_fallback.orientation_report(rgb, width, height)
    bins = tuple(min(max(values[index], 0.0), 1.0) for index in range(8))
    return OrientationReport(
        bins=bins,
        dominant_bin=min(max(int(round(values[8])), 0), 7),
    )


def uniformity_report(
    rgb_pixels: bytes | bytearray | memoryview,
    width: int,
    height: int,
) -> UniformityReport:
    rgb = _validate_rgb(rgb_pixels)
    _validate_dimensions(rgb, width, height, 8)
    values = _invoke("scope_blood_uniformity_report", rgb, 6, width, height)
    if values is None:
        return blood_fallback.uniformity_report(rgb, width, height)
    return UniformityReport(
        block_mean=values[0],
        block_stddev=max(values[1], 0.0),
        block_range=max(values[2], 0.0),
        flat_block_ratio=min(max(values[3], 0.0), 1.0),
        busy_block_ratio=min(max(values[4], 0.0), 1.0),
        block_count=max(int(round(values[5])), 0),
    )


def grid_report(
    rgb_pixels: bytes | bytearray | memoryview,
    width: int,
    height: int,
) -> GridReport:
    rgb = _validate_rgb(rgb_pixels)
    _validate_dimensions(rgb, width, height, 4)
    values = _invoke("scope_blood_grid_report", rgb, 16, width, height)
    if values is None:
        return blood_fallback.grid_report(rgb, width, height)
    return GridReport(cells=tuple(min(max(value, 0.0), 1.0) for value in values))


def specialist_report(
    rgb_pixels: bytes | bytearray | memoryview,
    width: int,
    height: int,
) -> SpecialistReport:
    return SpecialistReport(
        exposure=exposure_report(rgb_pixels),
        tone=tone_report(rgb_pixels),
        color=color_report(rgb_pixels),
        histogram=histogram_report(rgb_pixels),
        contrast=contrast_report(rgb_pixels),
        quadrant=quadrant_report(rgb_pixels, width, height),
        focus=focus_report(rgb_pixels, width, height),
        noise=noise_report(rgb_pixels, width, height),
        orientation=orientation_report(rgb_pixels, width, height),
        uniformity=uniformity_report(rgb_pixels, width, height),
        grid=grid_report(rgb_pixels, width, height),
    )
