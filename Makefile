.PHONY: install test lint typecheck migrate run rust-check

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
	uvicorn nailscope.main:app --reload

rust-check:
	cargo check --manifest-path rust/Cargo.toml
