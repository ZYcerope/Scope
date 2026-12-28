# Architecture

## Design intent

Scope is a modular monolith with explicit boundaries for HTTP, authentication, domain concepts, persistence, image processing, and optional compute runtimes.

The beta does not use microservices. A single deployable API keeps operations manageable while the codebase establishes boundaries that can later be extracted if measured workload requires them.

## Processing flow

1. A signed bearer token identifies the subject.
2. The request includes an explicit consent flag, consent-version identifier, and anatomical nail-site code.
3. The API applies request and file byte limits.
4. Pillow validates the actual image format, frame count, dimensions, pixel count, and decodability.
5. EXIF orientation is applied in memory. A bounded thumbnail is used to calculate technical brightness, contrast, and edge-strength metrics.
6. The original image is fingerprinted with HMAC-SHA256 and discarded after the request.
7. Observation metadata and an audit event are committed together.
8. The response contains technical quality properties only.

## Layers

### API

Owns routing, HTTP contracts, multipart validation, and response schemas.

### Core

Owns JWT verification, request IDs, and structured application logs.

### Domain

Defines the permitted nail-site vocabulary independently of FastAPI and SQLAlchemy.

### Services

Owns image inspection and fingerprinting. Quality signals are technical capture heuristics and must never be interpreted as disease features.

### Infrastructure

Owns asynchronous database sessions, SQLAlchemy records, and repository transactions.

### Machine learning

The model registry checks the configured manifest, confines artifact paths to the manifest directory, streams artifact digests, and blocks unapproved inference. An artifact hash is an integrity control, not clinical approval.

### Rust

The optional PyO3 extension provides a parallel RGB luminance statistic. The Python fallback preserves functionality when the compiled module is absent.

### Blood

The isolated Blood project calculates simple grayscale summary statistics through a fixed-width binary interface. The Python adapter uses a no-shell subprocess call, bounded input, a timeout, and strict output checks.

Blood remains experimental and is disabled by default. It is not used for authentication, cryptography, TLS, clinical inference, or safety decisions.

## Data boundaries

| Data | Beta behaviour |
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
