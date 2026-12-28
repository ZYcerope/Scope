.PHONY: install test lint typecheck migrate run rust-check blood-check

install:
	python -m pip install -e ".[dev]"

test:
	pytest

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
	cargo clippy --manifest-path rust/Cargo.toml -- -D warnings
	cargo test --manifest-path rust/Cargo.toml

blood-check:
	blood check experimental/blood-kernels/
	blood test experimental/blood-kernels/
	blood lint experimental/blood-kernels/
