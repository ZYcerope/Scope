# Architecture

## Design intent

Scope is a modular monolith with explicit boundaries for HTTP, authentication, domain concepts, persistence, computer-vision orchestration, YOLO26 detection, and native computation. It is a full backend only: there is no frontend, no template rendering, and no user interface code. The current release is `0.1.7-eta`.

The project does not use microservices. A single deployable API keeps operations manageable while preserving boundaries that can be extracted only when measured workload requires them.

## Processing flow

1. A signed bearer token identifies the subject. The token must pass signature, issuer, audience, role, required-claim, and maximum-lifetime checks.
2. The request includes an explicit consent flag, consent-version identifier, and anatomical nail-site code.
3. Middleware applies a process-local token-bucket rate limit per client address, except for the liveness endpoint.
4. The API checks declared content length and reads at most the configured upload limit plus one byte.
5. Binary signatures are sniffed before decoding. Only JPEG, PNG, and WebP are accepted, and Pillow must report the same format.
6. Pillow validates frame count, dimensions, decoded pixel count, and decodability. EXIF orientation is applied in memory.
7. When detection is enabled, the YOLO26 model runs on the decoded RGB image. Results are normalized to 0–1 coordinates and ordered by confidence.
8. A bounded thumbnail is produced with Lanczos resampling using `SCOPE_VISION_ANALYSIS_MAX_EDGE`.
9. The Rust base kernel computes luminance statistics, Sobel gradient statistics, Laplacian variance, colorfulness, saturation, local contrast, and exposure balance from a compact RGB byte buffer while the Python GIL is released.
10. The Rust extended kernel computes 22 additional metrics, a dHash, and an aHash from the same buffer while the GIL is released. The Rust histogram kernel computes 256-bin luminance entropy, clipping ratios, median, and 5th/95th percentiles.
11. The quality policy produces technical signals, a score from 0 to 100, and a gate value.
12. Original image bytes are fingerprinted with HMAC-SHA256 and discarded after the request.
13. Observation metadata, the advanced metric document, the detection list, and an audit event are committed together.

## Layers

### API

Owns routing, HTTP contracts, multipart validation, timeline deltas, and response schemas. CPU-heavy image inspection, including YOLO26 inference, is dispatched to a worker thread through an application-level semaphore so it does not block the asynchronous request loop and cannot oversubscribe the CPU.

### Core

Owns JWT verification, request IDs, structured application logs, and the token-bucket rate limiter. The limiter prunes stale buckets and has a hard maximum key count.

### Domain

Defines the permitted nail-site vocabulary, quality signal names, quality gate values, and the current analysis version (`cv-3`) independently of FastAPI and SQLAlchemy.

### Services

Owns image inspection, fingerprinting, and capture-quality policy. The image inspector validates the full payload, runs optional YOLO26 detection, and computes quality metrics on a bounded thumbnail. Quality signals are technical capture heuristics and must never be interpreted as disease features.

### Infrastructure

Owns asynchronous database sessions, SQLAlchemy records, repository transactions, and engine lifecycle. PostgreSQL uses configurable bounded connection pooling, connection pre-ping, and recycling. Engine pools are disposed during application shutdown.

### Machine learning

#### YOLO26 detection

`src/scope_backend/ml/yolo.py` wraps Ultralytics YOLO26. The detector loads its model lazily, caches one instance per configuration, serializes prediction calls with a lock, and raises a typed `DetectionUnavailableError` when a model cannot be loaded or cannot process an image. The observation route maps that error to HTTP 503 so a missing detector is visible instead of silently returning an empty result.

The default `yolo26n.pt` is a general COCO model. Nail-specific detection requires a trained YOLO26 model supplied through `SCOPE_YOLO_MODEL_PATH`. Weights are not shipped in the repository. Detection outputs are technical object boxes, not diagnosis.

#### Clinical model registry

The model registry checks the configured manifest, confines artifact paths to the manifest directory, streams artifact digests, and blocks unapproved inference. An artifact hash is an integrity control, not clinical approval. No clinical model weights are shipped and no diagnostic endpoint exists.

### Native compute (Rust)

The Rust/PyO3 extension is split into focused modules:

| Module | Responsibility |
|---|---|
| `lib.rs` | Python bindings, byte-buffer validation, GIL release, legacy and extended entry points |
| `stats.rs` | Stable online moments, histograms, quantiles, correlation, regression |
| `image.rs` | Luminance plane, integral image, bilinear resize, block-mean downsample |
| `filter.rs` | 3x3 kernels, Sobel gradient summaries, Laplacian, box and Gaussian blur, median filter |
| `color.rs` | RGB/HSV/YCbCr conversion, sRGB linearisation, contrast ratio, opponent channels, Hasler-Süsstrunk colorfulness |
| `texture.rs` | Uniform LBP histogram, GLCM features, Shannon entropy |
| `edges.rs` | Gradient orientation histogram, Harris corner summary |
| `descriptor.rs` | dHash, aHash, Hamming distance and hex parsing |
| `quality.rs` | Immerkaer-style noise estimate, JPEG-style blockiness, exposure shape and balance, 256-bin histogram summary |
| `pipeline.rs` | Combined extended metric computation and descriptor assembly |
| `vision.rs` | Base computer-vision kernel and the original 13-value metric tuple |

The RGB buffer is copied once into owned memory before the GIL is released. Rayon parallelises rows for luminance, gradient, Laplacian, and colour passes. Small buffers stay on serial reductions where that avoids scheduling overhead.

The Python fallback implements the same definitions with online variance and no compiled extension. Parity checks validate the fallback against the native kernel during verification.

## Data boundaries

| Data | Behaviour |
|---|---|
| Original image bytes | Decoded in memory and discarded |
| Image fingerprint | HMAC-SHA256 with a server-side secret |
| YOLO26 detections | Class identifier, class name, confidence, normalized bounding box; stored as JSON |
| Perceptual hashes | 64-bit dHash and aHash technical descriptors, subject-scoped |
| Image dimensions and format | Stored |
| Technical metrics | Stored as columns and in the `advanced_metrics` JSON document |
| Model artifacts | Not shipped; operator supplies trusted weights |
