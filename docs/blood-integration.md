# Experimental Blood integration

## What is included

Scope pins the Blood compiler at 0.0.25 for the experimental grayscale-statistics kernel under experimental/blood-kernels.

The kernel accepts a bounded grayscale byte plane on standard input and returns exactly 18 bytes:

| Offset | Type | Meaning |
|---:|---|---|
| 0 | unsigned 64-bit little-endian | Pixel count |
| 8 | unsigned 64-bit little-endian | Sum of grayscale values |
| 16 | unsigned 8-bit | Minimum value |
| 17 | unsigned 8-bit | Maximum value |

The maximum input is 20,000,000 bytes. The Python adapter validates the response size, pixel count, value bounds, process exit code, and timeout.

## Why Blood is isolated

Blood is an early pre-alpha language. Its maintainers warn that the ownership checker has known gaps and that cryptography and TLS are unaudited. Scope therefore uses Blood only for a small, pure numerical experiment.

Blood is not used for authentication, token handling, cryptographic operations, TLS, HTTP ingress, clinical model inference, disease classification, or safety decisions.

## Toolchain

The CI workflow downloads the official Linux x86-64 archive for Blood 0.0.25 and verifies its SHA-256 against the release checksum file before execution.

The supported Linux binary requires glibc 2.27+, Clang 16+, and an x86-64-v3 capable CPU. Other platforms must use a matching upstream archive and are not covered by this CI job.

## Local verification

Install Blood 0.0.25 from the official release archive and place the blood executable and its accompanying std-store together on your local installation path.

From the repository root:

~~~bash
blood --version
blood check experimental/blood-kernels/
blood test experimental/blood-kernels/
blood lint experimental/blood-kernels/
blood build scope_blood_kernels.main -o /tmp/scope-blood-kernel
~~~

Verify the binary protocol:

~~~bash
python - <<'PY'
import struct
import subprocess

pixels = bytes([0, 10, 255])
result = subprocess.run(
    ["/tmp/scope-blood-kernel"],
    input=pixels,
    capture_output=True,
    check=True,
    timeout=2,
)
assert struct.unpack("<QQBB", result.stdout) == (3, 265, 0, 255)
PY
~~~

## Python adapter

scope_backend.compute.blood_kernel.BloodKernel accepts an executable path and optional argument tuple. It never invokes a shell and does not load arbitrary shared libraries into the API process.

The adapter is a boundary for experimentation, not an assertion that Blood is ready to replace Rust or Python in the production request path.
