# Architecture

## Design intent

Scope is a modular monolith with explicit boundaries for HTTP, authentication, domain concepts, persistence, image processing, and native computation.

The project does not use microservices. A single deployable API keeps operations manageable while preserving boundaries that can be extracted only when measured workload requires them.

## Processing flow

1. A signed bearer token identifies the subject.
2. The request includes an explicit consent flag, consent-version identifier, and anatomical nail-site code.
3. The API applies request and file byte limits.
4. Pillow validates the actual image format, frame count, dimensions, pixel count, and decodability.
5. EXIF orientation is applied in memory. A bounded thumbnail is used to calculate technical luminance, contrast, and edge-strength metrics.
6. The Python/Rust compute interface calculates RGB luminance statistics. Rust is used when its extension is installed; the typed Python implementation remains available as a fallback.
7. Original image bytes are fingerprinted with HMAC-SHA256 and discarded after the request.
8. Observation metadata and an audit event are committed together.

## Layers

### API

Owns routing, HTTP contracts, multipart validation, and response schemas. CPU-heavy image inspection is dispatched to a worker thread so it does not block the asynchronous request loop.

### Core

Owns JWT verification, request IDs, and structured application logs.

### Domain

Defines the permitted nail-site vocabulary independently of FastAPI and SQLAlchemy.

### Services

Owns image inspection and fingerprinting. The image inspector validates the full payload but computes metrics on a bounded thumbnail. Quality signals are technical capture heuristics and must never be interpreted as disease features.

### Infrastructure

Owns asynchronous database sessions, SQLAlchemy records, repository transactions, and engine lifecycle. PostgreSQL uses configurable bounded connection pooling, connection pre-ping, and recycling. Engine pools are disposed during application shutdown.

### Machine learning

The model registry checks the configured manifest, confines artifact paths to the manifest directory, streams artifact digests, and blocks unapproved inference. An artifact hash is an integrity control, not clinical approval. No model weights are shipped.

### Native compute

The Rust/PyO3 extension accepts a compact byte buffer, copies it into owned memory, and releases the Python GIL during computation. Rayon is used for larger buffers, while small buffers use a serial reduction to avoid parallel scheduling overhead. Both paths use stable online/mergeable moments for variance.

The Python fallback implements the same luminance definition and online variance calculation. This keeps local development functional without compiling native code.

## Data boundaries

| Data | Behaviour |
|---|---|
| Original image bytes | Decoded in memory and discarded |
| Image fingerprint | HMAC-SHA256 with a server-side secret |
| Image dimensions and format | Stored |
| Technical brightness and contrast | Stored as capture-quality metadata |
| Anatomical site code | Stored as a controlled enum |
| Subject reference | Taken from the signed token subject |
| Consent version | Stored with the observation |
| Request correlation ID | Stored with the audit event |
| Disease label | Not generated |
| Clinical recommendation | Not generated |

The HMAC key is separate from the database. Rotating it changes future fingerprints and requires an explicit operational decision.

## Longitudinal view

Timeline queries are scoped to the authenticated subject and one anatomical site. Brightness and contrast deltas compare capture conditions across observations. They do not indicate disease progression.

## Scaling path

The next architectural step is driven by measurements, not fashion. Establish request latency, decode time, database query cost, memory pressure, and concurrent upload behaviour before introducing queues, object storage, or separately deployed inference workers.

A durable image store requires a retention schedule, encryption and key management, access auditing, deletion semantics, and a privacy review.
