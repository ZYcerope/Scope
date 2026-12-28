.PHONY: install test lint typecheck migrate run rust-check verify image

install:
	python -m pip install -e ".[dev]"

test:
	python -m pytest

lint:
	ruff check .

typecheck:
	mypy src

migrate:
	alembic upgrade head

run:
	uvicorn scope_backend.main:app --reload

rust-check:
	cargo fmt --manifest-path rust/Cargo.toml -- --check
	cargo clippy --manifest-path rust/Cargo.toml --all-targets -- -D warnings
	cargo test --manifest-path rust/Cargo.toml --release
	maturin develop --manifest-path rust/Cargo.toml --release

verify: lint typecheck test rust-check

image:
	docker build --tag scope:local .
