# Changelog

Semua perubahan penting Scope dicatat di sini. Format mengikuti Keep a Changelog, dengan nomor versi prarilis yang melompat sesuai tahap rilis proyek. Tanggal memakai WIB.

## 0.1.8-smaga - 2026-12-28

### Pembersihan kode

- Remove seven Rust source files that the pipeline never called: correlation, quantiles, integral image, Sobel, blur, median filter, and Hamming distance. The native crate now exposes only `vision_metrics`, `extended_metrics`, and `histogram_summary`.
- Remove unused summary fields and helper methods from exposure, Harris corner, orientation, Laplacian, blockiness, noise, histogram, entropy, GLCM, colour conversion, and opponent colour modules. GLCM no longer computes unused correlation and entropy values, and the colour pass no longer duplicates colourfulness that the base kernel already calculates.
- Remove legacy Python helpers that only tests used: `luminance_statistics`, `perceptual_hash_native`, `hash_hamming_distance`, `verify_fingerprint`, and `create_perceptual_hash`.
- Remove redundant capability fields `extended_cv_metrics` and `perceptual_hash_kernel`; `native_capabilities` already reports the active native functions.
- Delete leftover Blood entries from `.dockerignore`.

### Kecepatan dan kestabilan

- Stop calling `session.refresh()` after saving an observation. SQLAlchemy 2.1 fetches server defaults such as `created_at` through `RETURNING` during the insert, so the extra SELECT is gone.
- Use LIFO connection pooling for PostgreSQL and SQLite engines.
- Add GZip response compression for payloads of 1024 bytes or more.
- Check the fingerprint key before reading and inspecting the upload, so an unconfigured server fails fast with `503`.
- Clear the detector cache during shutdown so model state does not outlive the app.

### API dan kualitas kode

- Constrain every detection bounding-box coordinate to the 0 to 1 range in `DetectionResponse`.
- Split upload validation, content-length checks, and fingerprint checks into small helpers in the observation route.
- Split image decoding from metric measurement in `ImageInspector`.
- Add a test for perceptual Hamming distance and tighten native capability tests so they also pass when the Rust extension is not installed.
- Bump the Rust crate and Python package to `0.1.8-smaga`.

### Dokumentasi

- Rewrite README and docs in a plain, hand-written voice. Add a short research note with sources for the serialization, database, and compression choices.
- Reduce Rust unit tests to forty-one after removing unused modules; all pass.

### Batas keselamatan

- Diagnosis penyakit, probabilitas penyakit, saran pengobatan, dan urgensi medis tetap dimatikan.
- Deteksi YOLO26 dan metrik citra tetap bukan temuan klinis.
- Bobot model tidak disertakan di repo dan byte gambar asli tidak disimpan.

## 0.1.7-eta - 2026-12-28

### YOLO26 detection

- Add `scope_backend.ml.yolo` with a lazy Ultralytics YOLO26 detector: model loading, thread-safe inference, confidence and image-size controls, maximum detection count, normalized bounding boxes, and confidence-ordered results.
- Add configuration for `SCOPE_YOLO_ENABLED`, `SCOPE_YOLO_MODEL_PATH` (default `yolo26n.pt`), `SCOPE_YOLO_CONFIDENCE`, `SCOPE_YOLO_IMAGE_SIZE`, `SCOPE_YOLO_DEVICE`, and `SCOPE_YOLO_MAX_DETECTIONS`.
- Run detection on the decoded, EXIF-normalized RGB image inside the bounded inspection worker thread; serialize model calls with an internal lock and cache detector instances.
- Add migration `0004_scope_yolo_detection` with the `detections` JSON column and persist detections for every observation.
- Extend observation responses with the `detections` list (`class_id`, `class_name`, `confidence`, normalized `bbox`).
- Return `503` when detection is enabled but the model cannot load or process an image.
- Extend `/v1/health/live` and `/v1/capabilities` with the YOLO engine, model, status, and reason instead of Blood kernel fields.
- Add Ultralytics as a runtime dependency and use CPU PyTorch in the production Docker image with the required OpenCV runtime libraries.
- Mount `./models` read-only in Compose and default the Compose model path to `models/nail-yolo26.pt`.

### Blood removal and histogram in Rust

- Remove the entire Blood integration: eleven kernel sources, package manifest, adapters, Python fallback, build script, tests, CI job, Docker stage, environment variable, and documentation.
- Add a Rust `histogram_summary` binding with a pure-Python fallback for 256-bin luminance entropy, shadow and highlight clipping ratios, median, and 5th/95th percentiles.
- Replace Blood exposure, tone, colour, histogram, and uniformity fields with the Rust histogram summary and extended metrics.
- Raise Rust unit tests to seventy-one with histogram clipping and entropy coverage.
- Bump the analysis pipeline to `cv-3`.

### Release and repository

- Keep all release work directly on `main`; no feature branches are used.
- Keep the commit author and contributor list limited to the repository owner, ZYcerope.
- Version the Python package, Rust crate, documentation, and changelog together as `0.1.7-eta`.

### Safety boundary

- Disease diagnosis, disease probabilities, treatment advice, and medical urgency remain disabled.
- YOLO26 detections and technical image measurements are not clinical findings.
- No trained model weights are committed; the default `yolo26n.pt` is a general COCO model downloaded by Ultralytics, and nail-specific weights must be supplied by the operator.
- Original image bytes are not persisted.

## 0.1.6-zeta - 2026-12-28

### Extended computer vision

- Add twenty-two extended metrics to the Rust kernel through a new `extended_metrics` PyO3 binding: luminance skewness and kurtosis, illumination balance, vertical and horizontal imbalance, Immerkaer-style noise estimate, quiet and busy residual ratios, JPEG-style blockiness, Harris corner ratio and response, orientation entropy and dominant bin, uniform LBP entropy and uniformity, GLCM contrast, homogeneity, and energy, Laplacian energy, chromatic ratio, hue entropy, and coarse histogram entropy.
- Add Rust `perceptual_hash` and `hamming_distance` bindings so the native pipeline computes dHash and Hamming distance without Python loops.
- Expand the Rust crate into layered modules: `stats`, `image`, `filter`, `color`, `texture`, `edges`, `descriptor`, `quality`, and `pipeline`, each with focused unit tests.
- Increase Rust unit tests to seventy covering moments, histograms, quantiles, correlation, integral images, resampling, kernel filters, blur, median filtering, colour conversion, opponent channels, colourfulness, LBP, GLCM, orientation, Harris corners, dHash, aHash, Hamming distance, noise, blockiness, exposure, and the extended pipeline.
- Add an equivalent pure-Python fallback for all extended metrics with parity tests against the native implementation.

### Blood specialist expansion

- Grow the Blood specialist library from one kernel to eleven exported C ABI kernels: exposure, tone, colour, histogram, contrast, quadrant, focus, noise, orientation, uniformity, and grid reports.
- Add thirty-three inline Blood tests across the eleven kernel files; all pass on the Blood VM engine.
- Extend the defensive `ctypes` loader to bind and validate every kernel with trap checks, finite-output validation, bounded output slots, and per-kernel Python fallback.
- Register all eleven symbols in `blood/package.blood` and build the package root into one shared library that exports every specialist function.
- Extend the inspection pipeline to run the full Blood specialist report and store the technical results in the observation `advanced_metrics` document.

### Backend and API

- Bump the analysis pipeline to `cv-2`, store the average hash with the perceptual hash, and add the extended metric document to every observation record without a schema migration.
- Extend `/v1/capabilities` with native capability names, Blood kernel count, and extended-metric availability.
- Extend `/v1/health/live` with the active Blood kernel count.
- Add `native_capabilities`, `native_capabilities` reporting, and `extended_metrics` to the compute package API.

### Release and repository

- Move all release work directly to the `main` branch; no feature branches are used.
- Keep the commit author and contributor list limited to the repository owner, ZYcerope.
- Version the Python package, Rust crate, Blood package, documentation, and changelog together as `0.1.6-zeta`.

### Safety boundary

- Disease diagnosis, disease probabilities, treatment advice, and medical urgency remain disabled.
- Technical image measurements are not clinical indicators.
- No trained model weights are included, and original image bytes are not persisted.

## 0.1.5-alpha - 2026-12-28

### Computer vision pipeline

- Expand the Rust/PyO3 kernel with parallel Sobel gradient statistics, gradient percentiles, Tenengrad, edge density, Laplacian focus variance, Hasler-Süsstrunk colorfulness, saturation, local block contrast, quadrant exposure balance, and horizontal/vertical gradient balance.
- Add a Rust module layout (`lib.rs`, `stats.rs`, `vision.rs`) with a single unified `vision_metrics` call that also returns luminance statistics.
- Reintroduce Blood as an isolated specialist kernel for luminance exposure reports: clipping ratios, histogram entropy, median, and 5th/95th percentiles.
- Load the Blood shared library defensively through `ctypes`, verify traps and output bounds, and fall back to an equivalent Python implementation on any failure.
- Add perceptual dHash fingerprints and Hamming-distance comparison for near-duplicate capture detection on timelines.

### Backend features

- Add an explicit quality policy with nine technical signals, a 0–100 quality score, and a two-state quality gate.
- Add migration 0003 with vision metrics, perceptual hash, analysis version, advanced metric details, and a subject/hash index.
- Extend observation responses and timeline responses with the new technical metrics and perceptual distance.
- Extend capabilities and liveness responses with the active native compute engine and exposure kernel.
- Add an asynchronous token-bucket rate limiter with bounded key memory, remaining-limit headers, and `Retry-After` responses.
- Add an inspection concurrency semaphore so CPU-heavy image work stays bounded under load.

### Security and reliability

- Sniff binary image signatures before decoding and require the Pillow format to match the signature.
- Enforce a maximum JWT lifetime in addition to signature, issuer, audience, required claims, and role checks.
- Add `Permissions-Policy`, cross-origin isolation headers, and production HSTS alongside the existing security headers.
- Validate negative content-length headers and keep upload, pixel, and analysis-size limits explicit.
- Preserve the worker-thread offload for CPU-heavy image operations and defensive Blood fallback behaviour.

### Native build and distribution

- Build and install the Blood specialist library in the multi-stage production image and point the runtime at it through `SCOPE_BLOOD_LIBRARY`.
- Add `scripts/build_blood.sh`, `blood-check`/`blood-build` Make targets, Blood CI checks, and optional Blood installation in `scripts/install_native.py`.
- Update the Rust crate, Python package, package version, README, documentation, and changelog together for 0.1.5-alpha.

### Repository ownership

- Keep repository history and authorship limited to the owner, ZYcerope.
- Keep CI read-only without bot commits, dependency bots, or automated pull requests.

### Safety boundary

- Disease diagnosis, disease probabilities, treatment advice, and medical urgency remain disabled.
- No trained model weights are included.
- Technical image measurements are not clinical indicators.
- Original image bytes are not persisted.

## 0.1.4-beta - 2026-12-28

### Performance and runtime

- Connect image feature extraction to the Rust/PyO3 luminance implementation.
- Replace Python-list transfer with a compact bytes interface.
- Release the Python GIL during native computation.
- Add serial and Rayon-parallel moment aggregation with numerically stable variance.
- Offload CPU-heavy image decoding and feature extraction from the async event loop.
- Add bounded PostgreSQL pool configuration and dispose cached engines during application shutdown.
- Compile the Rust extension in the multi-stage production Docker image.

### Reliability and quality

- Correct the optional native-function type declaration that failed strict mypy.
- Add regression coverage for image formats, decoded-pixel limits, numeric stability, and bytes-like inputs.
- Exercise the compiled extension from the Rust CI job.
- Apply real SQLite migration upgrades in CI.
- Add CI concurrency cancellation and keep GitHub Actions permissions read-only.

### Scope reduction

- Remove the experimental Blood integration, configuration, documentation, sources, tests, and CI job.
- Remove unused optional ML dependency bundles until a validated model workflow exists.
- Remove Dependabot automation to prevent automated dependency PRs and bot-authored repository changes.

### Safety boundary

- Disease diagnosis, disease probabilities, treatment advice, and medical urgency remain disabled.
- No trained model weights are included.
- Technical image measurements are not clinical indicators.
- Original image bytes are not persisted.

## 0.1.3-beta - 2026-12-27

- Establish the Scope backend namespace and layered Python/Rust foundation.
- Add site-specific observations, image integrity checks, technical image metrics, and audit records.
- Add strict JWT validation, structured logging, database migrations, and model artifact integrity checks.
- Add the optional native Rust compute extension.

## 0.1.2 - 2026-12-26

- Add the initial FastAPI application factory, settings model, and `/v1/health` endpoints.
- Add subject-scoped observation records with SQLAlchemy and Alembic.
- Add the first luminance statistics path with a pure-Python fallback.
- Add basic security headers and request correlation identifiers.

## 0.1.1 - 2026-12-25

- Start the Scope backend project as a research-only nail-image observation backend.
- Add the first package metadata, environment template, and repository documentation.
- Define the clinical safety boundary: technical image measurements only, no disease diagnosis, no treatment advice, and no raw-image retention.
