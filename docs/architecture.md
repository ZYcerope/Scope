# Architecture

## Design intent

Scope is a modular monolith with explicit boundaries for HTTP, authentication, domain concepts, persistence, computer-vision orchestration, and native computation. It is a full backend only: there is no frontend, no template rendering, and no user interface code.

The project does not use microservices. A single deployable API keeps operations manageable while preserving boundaries that can be extracted only when measured workload requires them.

## Processing flow

1. A signed bearer token identifies the subject. The token must pass signature, issuer, audience, role, required-claim, and maximum-lifetime checks.
2. The request includes an explicit consent flag, consent-version identifier, and anatomical nail-site code.
3. Middleware applies a process-local token-bucket rate limit per client address, except for the liveness endpoint.
4. The API checks declared content length and reads at most the configured upload limit plus one byte.
5. Binary signatures are sniffed before decoding. Only JPEG, PNG, and WebP are accepted, and Pillow must report the same format.
6. Pillow validates frame count, dimensions, decoded pixel count, and decodability. EXIF orientation is applied in memory.
7. A bounded thumbnail is produced with Lanczos resampling using `SCOPE_VISION_ANALYSIS_MAX_EDGE`.
8. The Rust kernel computes luminance statistics, Sobel gradient statistics, Laplacian variance, colorfulness, saturation, local contrast, and exposure balance from a compact RGB byte buffer while the Python GIL is released.
9. The Blood specialist kernel computes the luminance histogram, entropy, clipping ratios, median, and 5th/95th percentiles from the same buffer. If the library is missing or fails, an equivalent Python fallback runs.
10. A 9 × 8 grayscale thumbnail produces a 64-bit dHash perceptual fingerprint.
11. The quality policy produces technical signals, a score from 0 to 100, and a gate value.
12. Original image bytes are fingerprinted with HMAC-SHA256 and discarded after the request.
13. Observation metadata, advanced metric details, and an audit event are committed together.

## Layers

### API

Owns routing, HTTP contracts, multipart validation, timeline deltas, and response schemas. CPU-heavy image inspection is dispatched to a worker thread through an application-level semaphore so it does not block the asynchronous request loop and cannot oversubscribe the CPU.

### Core

Owns JWT verification, request IDs, structured application logs, and the token-bucket rate limiter. The limiter prunes stale buckets and has a hard maximum key count.

### Domain

Defines the permitted nail-site vocabulary, quality signal names, quality gate values, and the current analysis version independently of FastAPI and SQLAlchemy.

### Services

Owns image inspection, fingerprinting, and capture-quality policy. The image inspector validates the full payload but computes metrics on a bounded thumbnail. Quality signals are technical capture heuristics and must never be interpreted as disease features.

### Infrastructure

Owns asynchronous database sessions, SQLAlchemy records, repository transactions, and engine lifecycle. PostgreSQL uses configurable bounded connection pooling, connection pre-ping, and recycling. Engine pools are disposed during application shutdown.

### Machine learning

The model registry checks the configured manifest, confines artifact paths to the manifest directory, streams artifact digests, and blocks unapproved inference. An artifact hash is an integrity control, not clinical approval. No model weights are shipped.

### Native compute

#### Rust

The Rust/PyO3 extension is split into three modules:

| Module | Responsibility |
|---|---|
| `lib.rs` | Python bindings, byte-buffer validation, GIL release, legacy luminance entry point |
| `stats.rs` | Stable online moments and mergeable aggregation across Rayon workers |
| `vision.rs` | Luminance plane, Sobel gradients with percentile histogram, Laplacian variance, colorfulness, saturation, local contrast, quadrant exposure balance |

The RGB buffer is copied once into owned memory before the GIL is released. Rayon parallelises rows for luminance, gradient, Laplacian, and colour passes. Small buffers stay on serial reductions where that avoids scheduling overhead.

The Python fallback implements the same definitions with online variance and no compiled extension. A parity check validates the fallback against the native kernel during verification.

#### Blood

`blood/exposure.blood` exports a narrow C ABI function for exposure analysis. `blood/package.blood` declares the exported symbol in its FFI manifest. The Python adapter in `src/scope_backend/compute/blood.py` loads the shared library from `SCOPE_BLOOD_LIBRARY`, the installed package root, or a local `blood` folder. It registers each calling thread with `blood_thread_enter`, invokes the kernel, checks the return code and trap code, validates finite outputs, and leaves the runtime thread state in `finally`.

Blood 0.0.25 is upstream pre-alpha software. Scope therefore treats it as an optional specialist kernel: any load failure, trap, non-zero code, or non-finite output falls back to the Python implementation. The API never fails only because Blood is unavailable. Capabilities and liveness report `blood` or `python_fallback` so operators can see the active engine.

## Data boundaries

| Data | Behaviour |
|---|---|
| Original image bytes | Decoded in memory and discarded |
| Image fingerprint | HMAC-SHA256 with a server-side secret |
| Perceptual hash | 64-bit dHash technical descriptor, subject-scoped |
| Image dimensions and format | Stored |
| Luminance and contrast metrics | Stored as capture-quality metadata |
| Gradient, focus, colour, entropy, clipping ratios | Stored as capture-quality metadata |
| Quality score and signals | Stored as capture-quality metadata |
| Anatomical site code | Stored as a controlled enum |
| Subject reference | Taken from the signed token subject |
| Consent version | Stored with the observation |
| Request correlation ID | Stored with the audit event |
| Disease label | Not generated |
| Clinical recommendation | Not generated |

The HMAC key is separate from the database. Rotating it changes future fingerprints and requires an explicit operational decision. Perceptual hashes are approximate image descriptors; treat them as technical metadata, keep them subject-scoped, and do not treat them as reversible or as clinical features.

## Longitudinal view

Timeline queries are scoped to the authenticated subject and one anatomical site. Brightness and contrast deltas compare capture conditions across observations. Perceptual distance reports the Hamming distance between consecutive 64-bit dHash values as a technical near-duplicate indicator. None of these values indicates disease progression.

## Scaling path

The next architectural step is driven by measurements, not fashion. Establish request latency, decode time, database query cost, memory pressure, and concurrent upload behaviour before introducing queues, object storage, or separately deployed inference workers.

A durable image store requires a retention schedule, encryption and key management, access auditing, deletion semantics, and a privacy review.
