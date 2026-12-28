.PHONY: install test lint typecheck migrate run rust-check blood-check blood-build verify image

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
	cargo build --manifest-path rust/Cargo.toml --release
	python scripts/install_native.py
	python -m pytest tests/test_compute.py

blood-check:
	cd blood && blood check && blood test --engine vm

blood-build:
	sh scripts/build_blood.sh

verify: lint typecheck test rust-check blood-check

image:
	docker build --tag scope:local .
