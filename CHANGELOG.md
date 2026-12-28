# Changelog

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
