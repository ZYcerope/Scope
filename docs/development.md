# Development guide

## Requirements

- Python 3.15
- PostgreSQL for production-like development
- Rust 1.101.0 and a C build toolchain for the native extension
- Blood 0.0.25 and Clang 16 or newer for the specialist exposure kernel
- Docker for the production-like container workflow

## Install

~~~bash
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
cp .env.example .env
~~~

Set fresh JWT and fingerprint secrets before starting the service. Use different values for the two settings.

## Database

Create a PostgreSQL database using the connection URL configured by `SCOPE_DATABASE_URL` for production-like work. For local work, the default SQLite URL is accepted. Apply migrations:

~~~bash
alembic upgrade head
~~~

Inspect migration history:

~~~bash
alembic history
~~~

Migration `0003_scope_alpha_vision` adds the computer-vision metrics, perceptual hash, analysis version, advanced metric details, and the subject/perceptual-hash index.

## Run the service

~~~bash
uvicorn scope_backend.main:app --reload
~~~

## Quality checks

~~~bash
ruff check .
mypy src
pytest
cargo fmt --manifest-path rust/Cargo.toml -- --check
cargo clippy --manifest-path rust/Cargo.toml --all-targets -- -D warnings
cargo test --manifest-path rust/Cargo.toml --release
cd blood && blood check && blood test --engine vm
alembic upgrade head
~~~

The Makefile exposes the local verification sequence:

~~~bash
make verify
~~~

## Native Rust extension

Build the extension library and install it into the active Python environment:

~~~bash
cargo build --manifest-path rust/Cargo.toml --release
python scripts/install_native.py
pytest tests/test_compute.py
~~~

The Python fallback remains available when the native extension is not installed. The production Docker build compiles and installs the native module automatically.

## Blood specialist kernel

Install Blood 0.0.25 and make sure Clang 16 or newer is on `PATH`. Then run:

~~~bash
sh scripts/build_blood.sh
SCOPE_BLOOD_LIBRARY="$PWD/blood/libscope_blood.so" pytest tests/test_blood_bridge.py tests/test_image_inspection.py tests/test_extended_compute.py
~~~

`scripts/build_blood.sh` runs `blood check`, `blood test --engine vm`, and builds `blood/libscope_blood.so` from the `scope_blood` package root so all eleven kernels are exported with one header. `scripts/install_native.py` also copies the Blood library to the Python environment when it exists. The Blood library is optional at runtime: the Python fallback in `src/scope_backend/compute/blood.py` and `blood_fallback.py` is used when the library is absent or a kernel fails.

## Native Rust modules

The Rust crate is organised under `rust/src` into `stats`, `image`, `filter`, `color`, `texture`, `edges`, `descriptor`, `quality`, `vision`, and `pipeline`. Each module owns its unit tests. The Python adapter `src/scope_backend/compute/native.py` validates shapes and exposes typed results; `fallback.py` provides the equivalent pure-Python extended metrics.

On a CPU without AVX2 and BMI2, build with `BLOOD_CPU=generic`.

## Machine-learning boundary

No model weights are included and no disease inference is enabled. The optional registry checks artifact integrity and blocks unapproved models. Do not add model checkpoints, private datasets, API credentials, or patient images.

## Configuration

All environment variables use the `SCOPE_` prefix. The authoritative list is in `.env.example` and the `Settings` class in `src/scope_backend/config.py`. Runtime settings introduced in 0.1.5-alpha and retained in 0.1.6-zeta:

| Variable | Default | Purpose |
|---|---|---|
| `SCOPE_VISION_ANALYSIS_MAX_EDGE` | `1024` | Maximum thumbnail edge for computer-vision analysis |
| `SCOPE_INSPECTION_CONCURRENCY_LIMIT` | `4` | Maximum concurrent worker-thread inspections |
| `SCOPE_RATE_LIMIT_ENABLED` | `true` | Enable per-client token-bucket limiting |
| `SCOPE_RATE_LIMIT_REQUESTS` | `120` | Bucket capacity per window |
| `SCOPE_RATE_LIMIT_WINDOW_SECONDS` | `60` | Token refill window |
| `SCOPE_JWT_MAX_LIFETIME_SECONDS` | `86400` | Maximum permitted token lifetime |
| `SCOPE_BLOOD_LIBRARY` | empty | Explicit path to the Blood shared library |
