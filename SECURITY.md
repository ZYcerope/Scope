# Security policy

## Supported release

Security reports are accepted for the current default branch.

## Reporting

Do not publish exploit details, patient information, access tokens, private images, or database dumps in public issues. Use GitHub private vulnerability reporting when available, or contact the repository owner through a private channel.

Include the affected commit, component, impact, and a minimal reproduction that contains no personal or medical data.

## Current safeguards

- Upload byte and decoded-pixel limits.
- Content-based image format verification.
- JWT signature, issuer, audience, and time-claim validation.
- Subject-scoped record access.
- HMAC image fingerprints.
- No raw-image persistence in the current API.
- Non-root container execution and dropped Linux capabilities.
- Secrets are provided through environment configuration.

## Deployment requirements

The project is not production-hardened. Before handling real user or health information, add and review an external identity provider, key rotation, structured audit logging, rate limiting, database encryption and backup controls, dependency and container scanning, operational alerting, and an incident-response process.

Never commit .env files, private datasets, trained weights with restricted licences, or user images.
