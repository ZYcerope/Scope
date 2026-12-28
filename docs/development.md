# Development guide

## Requirements

- Python 3.15
- PostgreSQL
- Optional Rust 1.101
- Optional maturin for the Rust extension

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

Create a PostgreSQL database using the connection URL configured by NAILSCOPE_DATABASE_URL. Apply migrations:

~~~bash
alembic upgrade head
~~~

Inspect migration history:

~~~bash
alembic history
~~~

## Run the service

~~~bash
uvicorn nailscope.main:app --reload
~~~

## Quality checks

~~~bash
ruff check .
mypy src
pytest
~~~

The coverage configuration enforces an 80 percent threshold when coverage is run explicitly:

~~~bash
coverage run -m pytest
coverage report
~~~

## Rust extension

The extension is optional and has a pure-Python fallback.

~~~bash
python -m pip install maturin
maturin develop --manifest-path rust/Cargo.toml --release
cargo check --manifest-path rust/Cargo.toml
~~~

## Machine-learning dependencies

Install the ML extra only in an environment where compatible wheels are available:

~~~bash
python -m pip install -e ".[ml]"
~~~

Do not commit model checkpoints, private datasets, API credentials, or patient images. Model artifacts belong in controlled storage with documented provenance and access controls.

## Configuration

All environment variables use the NAILSCOPE_ prefix. The authoritative list is in .env.example and the Settings class in src/nailscope/config.py.
