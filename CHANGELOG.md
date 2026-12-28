# Changelog

## 0.1.3-beta - 2026-12-28

### Added

- Rename project identity to Scope and align the Python package namespace.
- Add site-specific nail observation records and longitudinal technical timelines.
- Add image brightness, contrast, and edge-strength metrics from bounded thumbnails.
- Add request IDs, JSON logs, response security headers, and observation audit records.
- Add database readiness endpoint and production configuration validation.
- Add an optional Blood 0.0.25 grayscale kernel with a bounded binary interface and Python adapter.
- Pin and checksum-verify Blood in a dedicated CI job.
- Improve model artifact path confinement, file-size limits, and streaming SHA-256 verification.

### Changed

- Set project version to 0.1.3-beta.
- Rename the optional PyO3 extension to scope_compute.
- Replace development database credentials with explicit environment placeholders.
- Keep Blood disabled by default and unavailable in production configuration.

### Not included

- Clinical diagnosis or treatment recommendations.
- Trained model weights.
- Clinical validation or regulatory clearance.
- Raw image storage.
