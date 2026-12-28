from __future__ import annotations

import ctypes
import math
import os
from collections.abc import Callable
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import cast

_LIBRARY_NAMES = ("libscope_blood.so", "libscope_blood.dylib", "scope_blood.dll")
_OUTPUT_SLOTS = 6
_REPORT_FUNCTION = "scope_blood_exposure_report"
_TRAP_MESSAGE_LIMIT = 200


@dataclass(frozen=True, slots=True)
class ExposureReport:
    shadow_clip_ratio: float
    highlight_clip_ratio: float
    entropy_bits: float
    median_luminance: float
    p05_luminance: float
    p95_luminance: float

    @property
    def dynamic_range(self) -> float:
        return max(self.p95_luminance - self.p05_luminance, 0.0)


class _BloodRuntime:
    def __init__(self, library: ctypes.CDLL) -> None:
        raw_report = getattr(library, _REPORT_FUNCTION)
        enter_name = "blood_thread_enter"
        leave_name = "blood_thread_leave"
        trap_code_name = "blood_last_trap_code"
        trap_message_name = "blood_last_trap_msg"
        raw_report.argtypes = [
            ctypes.c_char_p,
            ctypes.c_size_t,
            ctypes.POINTER(ctypes.c_double),
            ctypes.c_size_t,
        ]
        raw_report.restype = ctypes.c_int32
        self._report = cast(
            Callable[[bytes, int, AnyDoubleArray, int], int],
            raw_report,
        )

        raw_enter = getattr(library, enter_name)
        raw_enter.argtypes = []
        raw_enter.restype = ctypes.c_int32
        self._enter = cast(Callable[[], int], raw_enter)

        raw_leave = getattr(library, leave_name)
        raw_leave.argtypes = []
        raw_leave.restype = None
        self._leave = cast(Callable[[], None], raw_leave)

        raw_trap = getattr(library, trap_code_name)
        raw_trap.argtypes = []
        raw_trap.restype = ctypes.c_int32
        self._trap_code = cast(Callable[[], int], raw_trap)

        raw_message = getattr(library, trap_message_name)
        raw_message.argtypes = []
        raw_message.restype = ctypes.c_char_p
        self._trap_message = cast(Callable[[], bytes | None], raw_message)

    def report(self, rgb: bytes) -> ExposureReport:
        if self._enter() != 0:
            raise RuntimeError("The Blood runtime could not attach to this thread.")
        try:
            output = (ctypes.c_double * _OUTPUT_SLOTS)()
            code = self._report(rgb, len(rgb), output, _OUTPUT_SLOTS)
            if code == 0 and self._trap_code() != 0:
                raise RuntimeError(self.trap_description())
            if code != 0:
                raise RuntimeError(f"The Blood exposure kernel returned code {code}.")
            values = tuple(float(output[index]) for index in range(_OUTPUT_SLOTS))
            if not all(math.isfinite(value) for value in values):
                raise RuntimeError("The Blood exposure kernel returned a non-finite value.")
            return ExposureReport(
                shadow_clip_ratio=min(max(values[0], 0.0), 1.0),
                highlight_clip_ratio=min(max(values[1], 0.0), 1.0),
                entropy_bits=max(values[2], 0.0),
                median_luminance=min(max(values[3], 0.0), 1.0),
                p05_luminance=min(max(values[4], 0.0), 1.0),
                p95_luminance=min(max(values[5], 0.0), 1.0),
            )
        finally:
            self._leave()

    def trap_description(self) -> str:
        message = self._trap_message()
        if not message:
            return "The Blood exposure kernel trapped without a message."
        return message.decode("utf-8", errors="replace")[:_TRAP_MESSAGE_LIMIT]


AnyDoubleArray = ctypes.Array[ctypes.c_double]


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
            return _BloodRuntime(library)
        except (OSError, AttributeError):
            continue
    return None


def blood_engine() -> str:
    return "blood" if _load_runtime() is not None else "python_fallback"


def exposure_report(rgb_pixels: bytes | bytearray | memoryview) -> ExposureReport:
    rgb = bytes(rgb_pixels)
    if not rgb or len(rgb) % 3 != 0:
        raise ValueError("RGB input must contain complete, non-empty pixel triplets.")

    runtime = _load_runtime()
    if runtime is not None:
        try:
            return runtime.report(rgb)
        except (RuntimeError, OSError):
            pass
    return _python_exposure_report(rgb)


def _python_exposure_report(rgb: bytes) -> ExposureReport:
    histogram = [0] * 256
    pixel_count = len(rgb) // 3
    for index in range(0, len(rgb), 3):
        luminance = int(
            0.2126 * rgb[index] + 0.7152 * rgb[index + 1] + 0.0722 * rgb[index + 2] + 0.5
        )
        histogram[min(max(luminance, 0), 255)] += 1

    total = float(pixel_count)
    shadow_count = sum(histogram[:8])
    highlight_count = sum(histogram[248:])
    entropy = 0.0
    for count in histogram:
        if count:
            probability = count / total
            entropy -= probability * math.log2(probability)

    def percentile(percentage: int) -> int:
        target = (pixel_count * percentage + 99) // 100
        cumulative = 0
        for value, count in enumerate(histogram):
            cumulative += count
            if cumulative >= target:
                return value
        return 255

    return ExposureReport(
        shadow_clip_ratio=shadow_count / total,
        highlight_clip_ratio=highlight_count / total,
        entropy_bits=entropy,
        median_luminance=percentile(50) / 255.0,
        p05_luminance=percentile(5) / 255.0,
        p95_luminance=percentile(95) / 255.0,
    )
