FROM python:3.15-slim AS builder

ENV CARGO_HOME=/opt/cargo
ENV RUSTUP_HOME=/opt/rustup
ENV PATH=/opt/cargo/bin:/opt/blood/bin:${PATH}
ENV PIP_DISABLE_PIP_VERSION_CHECK=1

RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates curl build-essential clang lld \
    && rm -rf /var/lib/apt/lists/*

RUN curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh -s -- -y --default-toolchain 1.101.0

RUN python -m pip install --no-cache-dir --upgrade pip hatchling maturin

WORKDIR /build/native

COPY rust/Cargo.toml ./Cargo.toml
COPY rust/src ./src

RUN maturin build --manifest-path Cargo.toml --release --interpreter python3 --out /wheels

WORKDIR /build/blood

COPY blood .

RUN curl -fsSL https://raw.githubusercontent.com/anomalyco/blood/v0.0.25/tools/install/install.sh -o /tmp/blood-install.sh \
    && sh /tmp/blood-install.sh --root /opt/blood --version 0.0.25 \
    && /opt/blood/bin/blood build scope_blood.exposure.exposure_report \
        --emit cdylib --emit-header exposure.h -o /build/libscope_blood.so

WORKDIR /build/python

COPY pyproject.toml README.md ./
COPY src ./src

RUN python -m pip wheel . --no-deps --no-build-isolation --wheel-dir /wheels

FROM python:3.15-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PIP_NO_CACHE_DIR=1
ENV PIP_DISABLE_PIP_VERSION_CHECK=1
ENV SCOPE_BLOOD_LIBRARY=/app/lib/libscope_blood.so

WORKDIR /app

COPY --from=builder /wheels /wheels
COPY --from=builder /build/libscope_blood.so /app/lib/libscope_blood.so

RUN python -m pip install --no-cache-dir /wheels/*.whl \
    && rm -rf /wheels \
    && groupadd --system scope \
    && useradd --system --gid scope --home-dir /app scope \
    && chmod 0555 /app/lib/libscope_blood.so

COPY migrations ./migrations
COPY alembic.ini ./

USER scope

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/v1/health/live', timeout=3).read()"

CMD ["uvicorn", "scope_backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
