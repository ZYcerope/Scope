# Development guide

## Requirements

- Python 3.15
- PostgreSQL for production-like development
- Rust 1.101.0 and a C build toolchain for the native extension
- Ultralytics YOLO26 through the `ultralytics` package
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

The `ultralytics` dependency installs PyTorch and OpenCV. On a CPU-only development machine, install the CPU PyTorch wheels before `pip install -e ".[dev]"`:

~~~bash
python -m pip install --index-url https://download.pytorch.org/whl/cpu torch torchvision
~~~

On a minimal Linux system, OpenCV also needs the runtime libraries `libgl1`, `libglib2.0-0`, and `libxcb1`. The production Docker image installs them and uses CPU PyTorch.

## Database

Create a PostgreSQL database using the connection URL configured by `SCOPE_DATABASE_URL` for production-like work. For local work, the default SQLite URL is accepted. Apply migrations:

~~~bash
alembic upgrade head
~~~

Inspect migration history:

~~~bash
alembic history
~~~

Migration `0003_scope_alpha_vision` adds the computer-vision metrics, perceptual hash, analysis version, advanced metric details, and the subject/perceptual-hash index. Migration `0004_scope_yolo_detection` adds the `detections` JSON column.

## Run the service

~~~bash
uvicorn scope_backend.main:app --reload
~~~

On the first request with `SCOPE_YOLO_MODEL_PATH=yolo26n.pt`, Ultralytics downloads the official pretrained weights to the working directory. To use custom nail weights, place them under `models/` (ignored by Git) and set `SCOPE_YOLO_MODEL_PATH=models/nail-yolo26.pt`.

## Quality checks

~~~bash
ruff check .
mypy src
pytest
cargo fmt --manifest-path rust/Cargo.toml -- --check
cargo clippy --manifest-path rust/Cargo.toml --all-targets -- -D warnings
cargo test --manifest-path rust/Cargo.toml --release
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
pytest tests/test_compute.py tests/test_extended_compute.py
~~~

The Python fallback remains available when the native extension is not installed. The production Docker build compiles and installs the native module automatically.

## Native Rust modules

The Rust crate is organised under `rust/src` into `stats`, `image`, `filter`, `color`, `texture`, `edges`, `descriptor`, `quality`, `vision`, and `pipeline`. Each module owns its unit tests. The Python adapter `src/scope_backend/compute/native.py` validates shapes and exposes typed results; `fallback.py` provides the equivalent pure-Python extended metrics and histogram summary.

The `histogram_summary` binding returns shadow clipping ratio, highlight clipping ratio, 256-bin luminance entropy, median, and 5th/95th percentiles.

## YOLO26 detection

Detection lives in `src/scope_backend/ml/yolo.py`.

- `YoloDetector` loads the model lazily, runs prediction under a lock, normalizes bounding boxes to 0–1, sorts by confidence, and caps results at `SCOPE_YOLO_MAX_DETECTIONS`.
- `get_yolo_detector` caches detector instances per configuration tuple.
- `YoloDetector.status()` reports `ready`, `disabled`, or `unavailable` without downloading weights.
- Unit tests in `tests/test_yolo_detection.py` replace the Ultralytics model factory with a fake model, so they do not need weights or a GPU.
- To check a real model locally, use a trusted weight file and a CPU PyTorch install. Do not commit weights.

## Machine-learning boundary

No trained clinical model weights are included and no disease inference is enabled. The optional clinical registry checks artifact integrity and blocks unapproved models. YOLO26 detections are technical object detections only. Do not add clinical checkpoints, private datasets, API credentials, or patient images.

## Configuration

All environment variables use the `SCOPE_` prefix. The authoritative list is in `.env.example` and the `Settings` class in `src/scope_backend/config.py`. Detection and inspection settings:

| Variable | Default | Purpose |
|---|---|---|
| `SCOPE_YOLO_ENABLED` | `true` | Enable YOLO26 detection during observation creation |
| `SCOPE_YOLO_MODEL_PATH` | `yolo26n.pt` | Official model name or local path to trusted YOLO26 weights |
| `SCOPE_YOLO_CONFIDENCE` | `0.25` | Minimum detection confidence |
| `SCOPE_YOLO_IMAGE_SIZE` | `640` | Inference image size passed to Ultralytics |
| `SCOPE_YOLO_DEVICE` | empty | Optional Ultralytics device, for example `cpu` or `0` |
| `SCOPE_YOLO_MAX_DETECTIONS` | `100` | Maximum detections returned per image |
| `SCOPE_VISION_ANALYSIS_MAX_EDGE` | `1024` | Maximum thumbnail edge for computer-vision analysis |
| `SCOPE_INSPECTION_CONCURRENCY_LIMIT` | `4` | Maximum concurrent worker-thread inspections |
| `SCOPE_RATE_LIMIT_ENABLED` | `true` | Enable per-client token-bucket limiting |
| `SCOPE_RATE_LIMIT_REQUESTS` | `120` | Bucket capacity per window |
| `SCOPE_RATE_LIMIT_WINDOW_SECONDS` | `60` | Token refill window |
| `SCOPE_JWT_MAX_LIFETIME_SECONDS` | `86400` | Maximum permitted token lifetime |
| `SCOPE_MODEL_MANIFEST_PATH` | empty | Optional clinical model manifest checked by the registry |
