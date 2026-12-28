# Security policy

## Scope

Security reports are accepted for the current default branch.

## Reporting

Do not publish exploit details, patient information, access tokens, private images, or database dumps in public issues. Use GitHub private vulnerability reporting when available, or contact the repository owner through a private channel.

Include the affected commit, component, impact, and a minimal reproduction that contains no personal or medical data.

## Current safeguards

- Upload byte and decoded-pixel limits.
- Content-based image format verification and bounded thumbnail processing.
- Decompression-bomb warning handling and rejection of multi-frame images.
- JWT signature, issuer, audience, and time-claim validation.
- Subject-scoped record access.
- HMAC image fingerprints.
- No raw-image persistence in the current API.
- CPU-heavy image processing dispatched through a worker thread.
- Request correlation IDs and security response headers.
- Database audit events for observation creation.
- Bounded PostgreSQL connection-pool settings and engine disposal on shutdown.
- Non-root container execution, read-only container filesystem, dropped Linux capabilities, and no-new-privileges.
- Secrets provided through environment configuration.
- Model-artifact path confinement, size limits, and streamed digest verification.
- CI with read-only repository permissions.

## Deployment requirements

This project is not approved for clinical use and is not a fully hardened medical-data platform. Before handling real user or health information, add and review a production identity provider, key rotation, rate limiting at the edge, database encryption and backup controls, dependency and container scanning, operational alerting, retention and deletion controls, and an incident-response process.

Never commit .env files, private datasets, trained weights with restricted licences, or user images.
