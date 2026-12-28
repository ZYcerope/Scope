# Scope

**Scope** is a high-performance, owner-maintained research backend for nail-image integrity checks, technical capture-quality measurements, and longitudinal observation records.

**Release:** 0.1.4-beta  
**Maintainer:** ZYcerope  
**Runtime:** Python 3.15 + Rust 1.101  
**Status:** Beta software for research workflows. It is not a medical device and does not diagnose disease.

> Scope records technical image observations only. It does not identify nail disorders, estimate disease risk, prescribe treatment, or determine medical urgency.

## Engineering focus

| Layer | Implementation | Purpose |
|---|---|---|
| HTTP API | Python 3.15, FastAPI | Typed contracts, request handling, validation |
| Domain and services | Python, Pydantic | Explicit boundaries and immutable inspection results |
| Persistence | PostgreSQL, SQLAlchemy async, Alembic | Subject-scoped records, indexed timelines, audit events |
| Native compute | Rust 1.101, PyO3, Rayon | Parallel RGB luminance statistics with GIL release |
| Image pipeline | Pillow, bounded 1024 px thumbnail | Format checks, EXIF orientation, capture metrics |
| Authentication | PyJWT, HS256 allow-list | Issuer, audience, time and subject validation |
| Runtime | Multi-stage Docker image | Native extension compiled into the production image |
| Quality | Ruff, mypy, pytest, Cargo, CI | Static analysis, unit tests, integration checks |

## 0.1.4-beta highlights

- Remove the experimental Blood language integration and all Blood runtime dependencies.
- Use one supported native compute path: Rust/PyO3 with a typed Python fallback.
- Pass RGB data as a compact byte buffer instead of allocating a Python integer list.
- Release the Python GIL during native computation.
- Use stable online variance reduction and parallel aggregation for larger image buffers.
- Route image decoding and feature extraction through a worker thread so CPU-heavy image work does not block the event loop.
- Add bounded PostgreSQL connection-pool settings and deterministic engine disposal during application shutdown.
- Build the Rust extension into the production container with a pinned toolchain.
- Expand regression tests for numeric stability, input validation, and image boundaries.
- Keep CI read-only: it verifies code and builds artifacts but does not create commits.
- Remove Dependabot automation so dependency bots do not open PRs or author repository changes.

## Capabilities

- Authenticated observation intake with explicit processing consent.
- JPEG, PNG, and WebP validation using decoded image content, not the client filename or MIME header.
- Upload byte limits, decoded-pixel limits, frame-count validation, and decompression-bomb handling.
- EXIF orientation normalisation and bounded thumbnail computation.
- Brightness, contrast, and edge-strength capture metrics.
- HMAC-SHA256 fingerprints without retaining original image bytes.
- Subject-scoped observation history and anatomical-site timelines.
- Technical brightness and contrast deltas between captures.
- Structured JSON logs, request correlation IDs, security response headers, and database audit records.
- Fail-closed model registry with artifact path confinement and streamed SHA-256 verification.

## Performance design

The request path is deliberately bounded. Uploaded bytes are limited before inspection; image dimensions and decoded pixel count are checked before full decoding; feature extraction uses a maximum 1024 × 1024 thumbnail.

CPU-heavy Pillow decoding and feature extraction run in a worker thread instead of occupying the async event loop. When the native extension is available, RGB statistics are computed in Rust. Small buffers use a serial reduction to avoid parallel scheduling overhead; larger buffers use Rayon. The Rust binding accepts bytes directly, copies once into owned memory, and releases the Python GIL while computing.

The Python implementation remains available as a compatibility fallback. It uses online variance rather than subtracting large squared sums, keeping numerical behaviour stable without a compiled extension.

No performance percentage is claimed without a reproducible benchmark on stated hardware. Use representative synthetic images and record CPU, memory, image dimensions, and concurrency before comparing builds.

## Clinical and privacy boundaries

The service reports technical image properties only. Brightness, contrast, resolution, and edge strength are capture-quality heuristics, not disease features or clinical evidence.

No trained model is shipped or enabled. The model registry does not make an unvalidated model available for inference. Clinical use would require documented intended use, permitted data provenance, expert-reviewed labels, patient-level splits, subgroup evaluation, calibration, external validation, clinical governance, and jurisdiction-specific regulatory review.

Original image bytes are decoded in memory and discarded after the request. The database stores metadata and a keyed fingerprint, not the original image. This is not a substitute for a full privacy, security, retention, and incident-response programme.

Read [Clinical Safety](docs/clinical-safety.md), [Data Governance](docs/data-governance.md), and [Security](SECURITY.md) before changing data handling or intended use.

## Architecture

~~~text
src/scope_backend/
  api/                 HTTP routes and response schemas
  core/                authentication and request observability
  domain/              anatomical-site and observation concepts
  infrastructure/      async database, records, repository
  ml/                  fail-closed model registry
  services/            image inspection and fingerprints
  compute/             Rust adapter and Python numerical fallback
rust/
  src/lib.rs             PyO3 and Rayon implementation
migrations/
  versions/              database schema history
tests/
docs/
models/
scripts/
~~~

The application remains a modular monolith. Separate services, queues, object storage, and model-serving infrastructure should only be introduced when measured load or governance requirements justify their operational cost.

## Quick start

Requirements:

- Python 3.15
- Rust 1.101.0 and a C build toolchain for native compute
- PostgreSQL for production-like use; SQLite is available for local development
- Docker for the container workflow

Create an environment and install development dependencies:

~~~bash
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
cp .env.example .env
~~~

Generate two different secrets. Use one for JWT verification and another for image fingerprints:

~~~bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
~~~

Replace the placeholders in .env. Never commit the real file.

Run local checks:

~~~bash
make verify
~~~

Build and install the native extension:

~~~bash
cargo build --manifest-path rust/Cargo.toml --release
python scripts/install_native.py
~~~

Start the API:

~~~bash
uvicorn scope_backend.main:app --reload
~~~

The default local API is at http://127.0.0.1:8000. Interactive API documentation is enabled in development and disabled in the production Compose configuration.

## Docker

The multi-stage Dockerfile compiles the native Rust extension in a builder stage and installs both the Python package and native wheel into a minimal Python runtime image.

~~~bash
docker compose up --build
~~~

The Compose service applies migrations before starting the API. It runs as a non-root user, uses a read-only root filesystem, drops Linux capabilities, and binds the published port to localhost by default.

## API surface

| Method | Endpoint | Description |
|---|---|---|
| GET | /v1/health/live | Process liveness |
| GET | /v1/health/ready | Database readiness |
| GET | /v1/capabilities | Enabled technical capabilities and model state |
| POST | /v1/observations | Validate and store observation metadata |
| GET | /v1/observations | List records for the authenticated subject |
| GET | /v1/observations/timeline | Site-specific technical timeline |
| GET | /v1/observations/{id} | Read one subject-owned observation |

See [API Guide](docs/api.md), [Architecture](docs/architecture.md), and [Development Guide](docs/development.md).

## Maintenance policy

Scope is maintained by ZYcerope alone at this stage. External pull requests are not accepted under the current maintenance policy. The CI workflow is read-only and does not make commits; automatic dependency PR creation is not configured.

The repository is public, but no licence has been selected. Public visibility alone does not grant permissions to use, modify, or redistribute the code. A licence should be added only after the owner chooses its terms.
