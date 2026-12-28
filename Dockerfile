FROM python:3.15-slim AS builder

ENV CARGO_HOME=/opt/cargo
ENV RUSTUP_HOME=/opt/rustup
ENV PATH=/opt/cargo/bin:${PATH}
ENV PIP_DISABLE_PIP_VERSION_CHECK=1

RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates curl build-essential \
    && rm -rf /var/lib/apt/lists/*

RUN curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh -s -- -y --default-toolchain 1.101.0

RUN python -m pip install --no-cache-dir --upgrade pip hatchling maturin

WORKDIR /build/native

COPY rust/Cargo.toml ./Cargo.toml
COPY rust/src ./src

RUN maturin build --manifest-path Cargo.toml --release --interpreter python3 --out /wheels

WORKDIR /build/python

COPY pyproject.toml README.md ./
COPY src ./src

RUN python -m pip wheel . --no-deps --no-build-isolation --wheel-dir /wheels

FROM python:3.15-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PIP_NO_CACHE_DIR=1
ENV PIP_DISABLE_PIP_VERSION_CHECK=1
ENV SCOPE_YOLO_MODEL_PATH=models/nail-yolo26.pt

WORKDIR /app

COPY --from=builder /wheels /wheels
COPY models ./models

RUN apt-get update && apt-get install -y --no-install-recommends libgl1 libglib2.0-0 libxcb1 \
    && rm -rf /var/lib/apt/lists/* \
    && python -m pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu torch torchvision \
    && python -m pip install --no-cache-dir /wheels/*.whl \
    && rm -rf /wheels \
    && groupadd --system scope \
    && useradd --system --gid scope --home-dir /app scope

COPY migrations ./migrations
COPY alembic.ini ./

USER scope

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/v1/health/live', timeout=3).read()"

CMD ["uvicorn", "scope_backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
