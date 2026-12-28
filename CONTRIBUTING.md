# Maintenance and contribution policy

Scope is maintained by ZYcerope alone at this stage. External pull requests are not accepted under the current maintenance policy. This policy may be changed by the repository owner.

## Engineering standards

- Keep HTTP transport, domain logic, services, persistence, and compute boundaries separate.
- Prefer typed interfaces, immutable result objects, and functions with explicit responsibilities.
- Do not add inline code comments. Put behavioural contracts and design reasoning in documentation.
- Keep runtime dependencies minimal and justify each new dependency.
- Preserve the bounded image-processing and subject-access boundaries.
- Add regression tests for behavioural changes.
- Run Ruff, mypy, pytest, Cargo formatting, Clippy, and Rust tests before changing the default branch.
- Do not add model output or diagnostic labels without independent clinical governance.

## Data policy

Do not add identifiable patient images, private health records, personal data, credentials, API tokens, or database dumps to commits, issues, pull requests, or test fixtures. Use synthetic fixtures or material with documented permissions.

## Release discipline

A version change must update Python package metadata, the package version, the Rust crate version, the README, and the changelog together. CI validates code and builds artifacts; it must not create or push commits.

## Medical scope

The current software records technical image measurements only. Any future change affecting clinical interpretation requires a documented intended use, expert review, validation evidence, privacy review, and jurisdiction-specific regulatory assessment.
