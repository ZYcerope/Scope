# Security policy

## Scope

Security reports are accepted for the current default branch of Scope 0.1.7-eta.

## Reporting

Do not publish exploit details, patient information, access tokens, private images, or database dumps in public issues. Use GitHub private vulnerability reporting when available, or contact the repository owner through a private channel.

Include the affected commit, component, impact, and a minimal reproduction that contains no personal or medical data.

## Current safeguards

- Upload byte, decoded-pixel, analysis-edge, and inspection-concurrency limits.
- Binary signature sniffing before decoding, content-based Pillow verification, and rejection of frames that do not match the detected format.
- Decompression-bomb warning handling and rejection of multi-frame or animated images.
- JWT signature, issuer, audience, role, time-claim, and maximum-lifetime validation with a single permitted algorithm.
- Subject-scoped record access; foreign-subject records return 404.
- HMAC-SHA256 image fingerprints with constant-time verification and a dedicated secret.
- Perceptual dHash and aHash metadata restricted to the owning subject, with input validation in the Hamming-distance comparison.
- No raw-image persistence in the current API.
- CPU-heavy image processing and YOLO26 inference dispatched through a bounded worker-thread semaphore, with a lock serializing model prediction.
- Token-bucket rate limiting with bounded key memory, `Retry-After`, and rate-limit response headers.
- Request correlation IDs, structured JSON logs, and hardened security response headers, including production HSTS.
- Database audit events for observation creation.
- Bounded PostgreSQL connection-pool settings and engine disposal on shutdown.
- Non-root container execution, read-only container filesystem, dropped Linux capabilities, and no-new-privileges.
- Secrets provided through environment configuration.
- Clinical model-artifact path confinement, size limits, and streamed digest verification.
- CI with read-only repository permissions and no automated commits or bots.

## Model-file security

YOLO26 weights are loaded by Ultralytics and PyTorch. Only load trusted model files from a controlled path. Do not accept model paths from API clients; the model path is operator configuration only. Keep custom weights outside Git, record their source and digest, and review them before deployment. The default `yolo26n.pt` is downloaded by Ultralytics from the official release assets on first use.

## Deployment requirements

This project is not approved for clinical use and is not a fully hardened medical-data platform. Before handling real user or health information, add and review a production identity provider, key rotation, rate limiting at the edge, database encryption and backup controls, dependency and container scanning, operational alerting, retention and deletion controls, and an incident-response process.

Never commit .env files, private datasets, trained weights with restricted licences, or user images.
