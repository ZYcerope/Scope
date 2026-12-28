# Development guide

## Requirements

- Python 3.15
- PostgreSQL for production-like development
- Rust 1.101.0 and maturin for the native extension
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

Create a PostgreSQL database using the connection URL configured by SCOPE_DATABASE_URL. Apply migrations:

~~~bash
alembic upgrade head
~~~

Inspect migration history:

~~~bash
alembic history
~~~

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
~~~

The Makefile exposes the complete local verification sequence:

~~~bash
make verify
~~~

## Native extension

The extension is optional during local development and has a typed Python fallback. Install it for native execution:

~~~bash
python -m pip install maturin
maturin develop --manifest-path rust/Cargo.toml --release
pytest tests/test_compute.py
~~~

The production Docker image builds the extension automatically.

## Machine-learning boundary

No model weights are included and no disease inference is enabled. The optional registry checks artifact integrity and blocks unapproved models. Do not add model checkpoints, private datasets, API credentials, or patient images.

## Configuration

All environment variables use the SCOPE_ prefix. The authoritative list is in .env.example and the Settings class in src/scope_backend/config.py.
