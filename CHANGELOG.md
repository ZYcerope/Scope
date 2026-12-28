# Changelog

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

## 0.1.3-beta - 2026-12-28

- Establish the Scope backend namespace and layered Python/Rust foundation.
- Add site-specific observations, image integrity checks, technical image metrics, and audit records.
- Add strict JWT validation, structured logging, database migrations, and model artifact integrity checks.
- Add the optional native Rust compute extension.
