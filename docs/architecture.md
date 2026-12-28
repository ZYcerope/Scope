# Architecture

## Design goal

NailScope is a layered backend with a small deployable core. Domain rules are separate from HTTP transport, database persistence, and optional machine-learning packages.

The first release is a modular monolith. It avoids premature microservices while preserving boundaries that can be extracted if workload and operational evidence justify doing so.

## Request flow

1. An authenticated subject submits an image with an explicit consent version.
2. The API applies a byte-size limit before decoding.
3. The inspector checks actual file content, accepted format, frame count, dimensions, and pixel count.
4. The service creates an HMAC fingerprint using a server-side secret.
5. The original image remains in memory and is discarded after the request.
6. The repository stores metadata and a timestamp against the authenticated subject.
7. The response reports only an observation ID, timestamp, dimensions, format, and technical quality gate.

## Layers

### API

Owns routes, HTTP status codes, authentication dependencies, and response schemas. It does not contain model implementation details or SQL query logic.

### Core

Contains cross-cutting security primitives. The JWT verifier expects a trusted issuer to mint signed tokens. Token issuance and account lifecycle are delegated to an identity provider.

### Domain

Defines observation concepts independently of FastAPI and SQLAlchemy.

### Services

Performs image integrity checks and privacy-preserving fingerprinting. The current image gate measures technical suitability, not clinical meaning.

### Infrastructure

Owns SQLAlchemy models, asynchronous database sessions, and repositories. It stores observation metadata rather than raw patient images.

### Machine learning

The ML layer is isolated behind model readiness and inference boundaries. No model weights are included. A matching artifact digest is necessary but not sufficient for deployment approval.

### Rust compute

The Rust extension is an optional numerical primitive exposed through PyO3. The Python fallback keeps environments without a compiled extension functional.

## Data boundaries

| Data | Current behaviour |
|---|---|
| Original image bytes | Validated in memory, then discarded |
| Image fingerprint | HMAC-SHA256 using a secret key |
| Image dimensions and format | Stored |
| Subject reference | Taken from the signed token subject |
| Consent version | Stored with the observation |
| Disease label | Not generated |
| Clinical recommendation | Not generated |

The HMAC secret must be kept separate from the database. Rotating it changes future fingerprints and should be handled as an explicit migration decision.

## Scaling path

The next architectural step is not automatically microservices. First establish representative image workloads, storage and consent requirements, and performance baselines.

A durable image store, queue, and inference worker are not enabled in this release. Adding them requires a documented retention policy, encryption and key management, deletion semantics, access audit, and clinical governance review.
