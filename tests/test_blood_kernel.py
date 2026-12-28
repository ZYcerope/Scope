import sys

import pytest

from scope_backend.compute.blood_kernel import BloodKernel, BloodKernelError


@pytest.mark.asyncio
async def test_validates_binary_kernel_output(tmp_path) -> None:
    executable = tmp_path / "fake_kernel.py"
    executable.write_text(
        "import struct, sys\n"
        "data = sys.stdin.buffer.read()\n"
        "sys.stdout.buffer.write("
        "struct.pack('<QQBB', len(data), sum(data), min(data), max(data)))\n",
        encoding="utf-8",
    )
    kernel = BloodKernel(sys.executable, (str(executable),))
    summary = await kernel.summarize_grayscale(bytes([0, 10, 255]))
    assert summary.pixel_count == 3
    assert summary.total == 265
    assert summary.minimum == 0
    assert summary.maximum == 255


@pytest.mark.asyncio
async def test_rejects_malformed_binary_output(tmp_path) -> None:
    executable = tmp_path / "bad_kernel.py"
    executable.write_text(
        "import sys\n"
        "sys.stdin.buffer.read()\n"
        "sys.stdout.buffer.write(b'bad')\n",
        encoding="utf-8",
    )
    kernel = BloodKernel(sys.executable, (str(executable),))
    with pytest.raises(BloodKernelError):
        await kernel.summarize_grayscale(bytes([1, 2, 3]))


@pytest.mark.asyncio
async def test_rejects_empty_input() -> None:
    kernel = BloodKernel(sys.executable)
    with pytest.raises(BloodKernelError):
        await kernel.summarize_grayscale(b"")
