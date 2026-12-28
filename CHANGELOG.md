# Changelog

## 0.1.0 - 2026-12-28

### Added

- Layered FastAPI backend foundation.
- JWT bearer verification with issuer, audience, and time-claim checks.
- Consent-aware observation intake.
- Image byte, format, frame, dimension, and pixel-count validation.
- HMAC fingerprinting without source-image persistence.
- Subject-scoped observation history.
- PostgreSQL persistence and Alembic migration.
- Fail-closed model registry.
- Optional Rust pixel-statistics extension with Python fallback.
- Docker Compose, CI, tests, security policy, and technical documentation.

### Not included

- Clinical diagnosis or treatment recommendations.
- Trained model weights.
- Clinical validation or regulatory clearance.
- Raw image storage.
