# Security policy

## Scope

Security reports are accepted for the current default branch.

## Reporting

Do not publish exploit details, patient information, access tokens, private images, or database dumps in public issues. Use GitHub private vulnerability reporting when available, or contact the repository owner through a private channel.

Include the affected commit, component, impact, and a minimal reproduction that contains no personal or medical data.

## Current safeguards

- Upload byte and decoded-pixel limits.
- Content-based image format verification and bounded thumbnail processing.
- JWT signature, issuer, audience, and time-claim validation.
- Subject-scoped record access.
- HMAC image fingerprints.
- No raw-image persistence in the current API.
- Request correlation IDs and security response headers.
- Database audit events for observation creation.
- Non-root container execution, read-only container filesystem, dropped Linux capabilities, and no-new-privileges.
- Secrets provided through environment configuration.
- Model-artifact path confinement, size limits, and streamed digest verification.
- Blood subprocess calls use no shell, a bounded input, a timeout, and strict output validation.

## Deployment requirements

The project is not production-hardened. Before handling real user or health information, add and review a production identity provider, key rotation, rate limiting at the edge, database encryption and backup controls, dependency and container scanning, operational alerting, and an incident-response process.

Blood is early pre-alpha. Scope does not use its cryptography or TLS and blocks its experimental runtime in production configuration.

Never commit .env files, private datasets, trained weights with restricted licences, or user images.
