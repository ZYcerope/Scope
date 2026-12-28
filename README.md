# NailScope AI

A research-stage backend for nail-image integrity checks and longitudinal observation records.

> **Clinical boundary:** This release does not diagnose disease, prescribe treatment, or replace a dermatologist. It validates image files and stores technical observation metadata only. No diagnostic model is bundled or enabled.

## At a glance

| Area | Implementation |
|---|---|
| API | FastAPI with typed contracts |
| Runtime | Python 3.15 |
| Native compute | Rust 1.101 with PyO3 |
| Persistence | PostgreSQL, SQLAlchemy 2.1, Alembic |
| Image handling | Pillow, bounded uploads, decoded-format validation |
| Authentication | Signed JWT bearer tokens |
| AI lifecycle | Fail-closed model registry |
| Quality | Pytest, Ruff, mypy, GitHub Actions |
| Deployment | Docker and Compose |

## Included

- Authenticated observation intake with explicit processing consent.
- Content-based image validation rather than trusting filenames or MIME headers.
- Upload-size and decoded-pixel limits.
- HMAC image fingerprints without retaining original images.
- Per-subject observation history and ownership checks.
- Technical image gate based on integrity and resolution only.
- Capability endpoint that explicitly reports diagnostic inference as disabled.
- Optional Rust pixel-statistics extension with a Python fallback.
- Database migration, CI, security policy, and developer documentation.

## Not enabled

- Disease diagnosis or differential-diagnosis output.
- Treatment recommendations or clinical risk scores.
- Model training on uploaded images.
- Raw image retention.
- Clinical accuracy or regulatory-clearance claims.

## Architecture

~~~text
src/nailscope/
  api/                 HTTP routes and transport schemas
  core/                authentication and shared primitives
  domain/              observation concepts
  infrastructure/      database, ORM records, repositories
  ml/                  model readiness and inference boundary
  services/            image inspection and HMAC fingerprinting
  compute.py           optional Rust-backed numerical primitive
rust/
  src/lib.rs            PyO3 extension
migrations/
  env.py
  versions/
tests/
docs/
models/
~~~

See docs/architecture.md, docs/clinical-safety.md, and docs/development.md.

## Runtime baseline

Versions were checked on 28 December 2026:

- Python 3.15.3
- Rust 1.101.0
- FastAPI 0.168.3
- SQLAlchemy 2.1.10
- PyO3 0.30.1

Machine-learning libraries are optional. Their wheels and accelerator support must be checked for the target platform before installation.

## Local setup

Requirements: Python 3.15, PostgreSQL, and a virtual environment.

~~~bash
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
cp .env.example .env
~~~

Generate independent JWT and fingerprint secrets:

~~~bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
~~~

Use different generated values for the two secrets. Never commit .env.

Create a PostgreSQL database and run:

~~~bash
alembic upgrade head
uvicorn nailscope.main:app --reload
~~~

API documentation is available at /docs while enabled. Liveness is at /v1/health/live and capabilities are at /v1/capabilities.

## Docker

Set the required secrets in .env and run:

~~~bash
docker compose up --build
~~~

Compose applies migrations before starting the API. The container runs as a non-root user.

## Optional Rust extension

The API works without the extension.

~~~bash
python -m pip install maturin
maturin develop --manifest-path rust/Cargo.toml --release
~~~

The extension exposes a numerical image-statistics primitive. It does not classify disease.

## API outline

| Method | Path | Purpose |
|---|---|---|
| GET | /v1/health/live | Process liveness |
| GET | /v1/capabilities | Enabled capabilities |
| POST | /v1/observations | Validate an image and record metadata |
| GET | /v1/observations | List the authenticated subject's observations |
| GET | /v1/observations/{id} | Read one owned observation |

Observation uploads require a signed bearer token and explicit consent fields. The submitted image is inspected in memory and is not persisted by this release.

## Research foundations

A 2026 prospective study of nail-disorder diagnosis reported substantial limitations in the evaluated general-purpose AI systems. A 2026 review also identified small datasets, limited external validation, and gaps in representation across skin tones and nail morphologies.

References:

- [npj Digital Medicine: prospective nail-disorder study (2026)](https://www.nature.com/articles/s41746-026-02850-9)
- [Reimagining Nail Health: The Next Frontier in Dermatologic Innovation (2026)](https://www.sciencedirect.com/science/article/pii/S2667026726000858)
- [FDA Clinical Decision Support Software Guidance, January 2026](https://www.fda.gov/regulatory-information/search-fda-guidance-documents/clinical-decision-support-software)

## Status

Version 0.1.0 is a backend foundation, not a clinically validated product. Future milestones include dataset governance, expert annotation, image acquisition standardisation, model evaluation, external validation, and reviewed clinical workflows.

Read CONTRIBUTING.md and SECURITY.md before contributing or reporting a vulnerability.
