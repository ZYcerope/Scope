from __future__ import annotations

import asyncio
from dataclasses import dataclass
import struct

from scope_backend.config import Settings, get_settings


class BloodKernelError(RuntimeError):
    pass


@dataclass(frozen=True, slots=True)
class GrayscaleSummary:
    pixel_count: int
    total: int
    minimum: int
    maximum: int


class BloodKernel:
    output_format = struct.Struct("<QQBB")

    def __init__(
        self,
        executable_path: str,
        arguments: tuple[str, ...] = (),
        timeout_seconds: float = 2.0,
        max_pixels: int = 20_000_000,
    ) -> None:
        if timeout_seconds <= 0:
            raise ValueError("The execution timeout must be positive.")
        if max_pixels < 1:
            raise ValueError("The maximum pixel count must be positive.")
        self.executable_path = executable_path
        self.arguments = arguments
        self.timeout_seconds = timeout_seconds
        self.max_pixels = max_pixels

    @classmethod
    def from_settings(cls, settings: Settings | None = None) -> BloodKernel:
        configured = settings or get_settings()
        if not configured.blood_kernel_enabled or not configured.blood_kernel_path:
            raise BloodKernelError("The experimental Blood kernel is disabled.")
        return cls(configured.blood_kernel_path, max_pixels=configured.upload_max_pixels)

    async def summarize_grayscale(self, pixels: bytes) -> GrayscaleSummary:
        if not pixels:
            raise BloodKernelError("The grayscale input is empty.")
        if len(pixels) > self.max_pixels:
            raise BloodKernelError("The grayscale input exceeds the configured limit.")

        try:
            process = await asyncio.create_subprocess_exec(
                self.executable_path,
                *self.arguments,
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
        except OSError as exc:
            raise BloodKernelError(
                "The experimental Blood executable could not be started."
            ) from exc

        try:
            stdout, stderr = await asyncio.wait_for(
                process.communicate(pixels),
                timeout=self.timeout_seconds,
            )
        except TimeoutError as exc:
            process.kill()
            await process.wait()
            raise BloodKernelError("The experimental Blood kernel timed out.") from exc

        if process.returncode != 0:
            detail = stderr[:512].decode("utf-8", errors="replace")
            raise BloodKernelError(f"The experimental Blood kernel failed: {detail}")
        if len(stdout) != self.output_format.size:
            raise BloodKernelError("The Blood kernel returned an invalid binary response.")

        pixel_count, total, minimum, maximum = self.output_format.unpack(stdout)
        if pixel_count != len(pixels):
            raise BloodKernelError("The Blood kernel returned an inconsistent pixel count.")
        if minimum > maximum or total > pixel_count * 255:
            raise BloodKernelError("The Blood kernel returned invalid summary values.")

        return GrayscaleSummary(
            pixel_count=pixel_count,
            total=total,
            minimum=minimum,
            maximum=maximum,
        )
