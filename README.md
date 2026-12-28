# Scope

**Scope** is a research-stage backend for nail-image integrity checks, technical image-quality assessment, and longitudinal observation records.

**Release:** 0.1.3-beta  
**Repository:** https://github.com/ZYcerope/Scope  
**Status:** Public beta foundation · Not a medical device · No disease diagnosis

> Scope does not diagnose, rule out, or predict disease. It does not prescribe treatment. It records technical image observations for research and future clinician-supervised workflows.

## Project overview

| Layer | Technology | Responsibility |
|---|---|---|
| API and orchestration | Python 3.15, FastAPI | HTTP contracts, validation, application services |
| Persistence | PostgreSQL, SQLAlchemy 2.1, Alembic | Observation metadata, timelines, audit records |
| Native compute | Rust 1.101, PyO3 | Optional high-throughput numerical primitives |
| Experimental compute | Blood 0.0.25 | Isolated grayscale-statistics kernel and verification tests |
| Image handling | Pillow | Safe decoding, EXIF orientation, bounded image metrics |
| Authentication | PyJWT | Strict bearer-token validation |
| Quality | Pytest, Ruff, mypy, Cargo, Blood CLI | Automated checks and regression coverage |
| Deployment | Docker Compose | Local API and database runtime |

## What works in this beta

- Authenticated image-observation intake with explicit processing consent.
- Content-based image validation, format allow-list, frame checks, byte limits, and decoded-pixel limits.
- EXIF orientation normalisation and bounded technical image-quality features.
- HMAC-SHA256 image fingerprints without retaining original images.
- Per-subject observation history and site-specific timelines.
- Technical change deltas for brightness and contrast between observations.
- Request correlation IDs, JSON logs, security response headers, and database audit events.
- Strict JWT issuer, audience, expiry, issued-at, subject, and role checks.
- PostgreSQL migrations and a development SQLite fallback.
- Fail-closed model registry with artifact-digest verification.
- Optional Rust/PyO3 numerical extension.
- An opt-in Blood subprocess adapter with bounded input, timeout, and fixed-width binary output validation.
- CI jobs for Python, Rust, and the pinned Blood compiler.

## Clinical and safety boundary

The current service reports technical image properties only. It does not identify nail disorders, assign disease probabilities, recommend treatment, or estimate medical urgency.

A technically acceptable photograph is not necessarily clinically informative. Brightness, contrast, and edge statistics are capture-quality heuristics, not disease indicators.

No trained model is shipped or enabled. Model deployment requires a defined intended use, documented data provenance, expert-confirmed labels, patient-level dataset separation, subgroup evaluation, calibration, external validation, clinical governance, and jurisdiction-specific regulatory review.

Read docs/clinical-safety.md before changing anything that could affect clinical interpretation.

## Architecture

~~~text
src/scope_backend/
  api/                 HTTP routes, schemas, request middleware
  core/                authentication, request context, structured logging
  domain/              nail-site and observation concepts
  infrastructure/      database sessions, records, repositories
  ml/                  model registry and fail-closed inference boundary
  services/            image inspection, fingerprints
  compute/             optional Blood subprocess adapter
  compute.py           optional Rust-backed numerical primitive
rust/
  src/lib.rs             PyO3 extension
experimental/
  blood-kernels/
    package.blood
    src/
      stats.blood        pure numerical kernel and tests
      main.blood         bounded stdin/stdout binary interface
migrations/
  versions/
tests/
docs/
models/
~~~

The architecture is intentionally a modular monolith. It keeps the operational core understandable while preserving explicit boundaries around persistence, compute, and future inference workloads.

## Version and toolchain policy

The beta version is 0.1.3-beta. The Python package metadata uses the equivalent PEP 440 pre-release form.

Toolchains are pinned in CI:

- Python 3.15.3
- Rust 1.101.0
- Blood 0.0.25
- FastAPI 0.168.3
- SQLAlchemy 2.1.10
- PyO3 0.30.1

Blood is deliberately isolated. The upstream project describes itself as early pre-alpha, warns that its ownership checker has known gaps, and states that its cryptography and TLS are unaudited. Scope does not use Blood cryptography or TLS and does not enable Blood kernels in production.

## Local development

Requirements:

- Python 3.15
- PostgreSQL for production-like development, or the SQLite development fallback
- Rust 1.101 and a C toolchain for the optional native extension
- Blood 0.0.25 and Clang 16+ for the experimental kernel checks

Create a virtual environment:

~~~bash
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
cp .env.example .env
~~~

Generate separate secrets for JWT signing and image fingerprints:

~~~bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
~~~

Use a different generated value for each secret. Replace the database password placeholder with a URL-safe value. Never commit .env.

Run the development API:

~~~bash
uvicorn scope_backend.main:app --reload
~~~

For the PostgreSQL Compose environment:

~~~bash
docker compose up --build
~~~

The API is available at http://127.0.0.1:8000. Development API docs are at /docs; production Compose disables interactive docs by default.

## Optional Rust extension

The API works without the compiled extension. Build it from the repository root:

~~~bash
python -m pip install maturin
maturin develop --manifest-path rust/Cargo.toml --release
~~~

The extension provides RGB luminance statistics. It does not classify images or make medical decisions.

## Experimental Blood kernel

The Blood project is isolated under experimental/blood-kernels. It computes count, sum, minimum, and maximum for a bounded grayscale byte plane. The Python adapter validates the executable result, enforces a timeout, and is disabled by default.

Blood is not part of the default production runtime. It must not be used for authentication, cryptography, TLS, clinical inference, or safety-critical decisions.

Read docs/blood-integration.md for exact build and verification commands.

## API

| Method | Endpoint | Purpose |
|---|---|---|
| GET | /v1/health/live | Process liveness |
| GET | /v1/health/ready | Database readiness |
| GET | /v1/capabilities | Enabled capabilities and model status |
| POST | /v1/observations | Validate an image and record metadata |
| GET | /v1/observations | List the authenticated subject's observations |
| GET | /v1/observations/timeline | Site-specific technical timeline |
| GET | /v1/observations/{id} | Read one owned observation |

Every observation upload requires a signed bearer token and explicit consent fields. The source image is decoded in memory and discarded; this release does not persist the original image.

See docs/api.md.

## Research and data governance

Scope is designed around careful dataset provenance, expert annotation, capture consistency, and independent validation. Public images are not automatically licensed for redistribution or training.

Read docs/data-governance.md before introducing datasets, labels, or model artifacts.

## Contributing

Start with CONTRIBUTING.md, SECURITY.md, and the architecture and safety documentation. Source files contain no inline comments; behavioural contracts and design reasoning belong in the documentation.
