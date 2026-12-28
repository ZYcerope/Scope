# Maintenance and contribution policy

Scope is maintained by ZYcerope alone at this stage. External pull requests are not accepted under the current maintenance policy. This repository has exactly one contributor and one author identity in its history. Bots, automated co-authors, dependency robots, and GitHub Actions commits are not permitted.

## Engineering standards

- Keep HTTP transport, domain logic, services, persistence, and compute boundaries separate.
- Prefer typed interfaces, immutable result objects, and functions with explicit responsibilities.
- Do not add inline code comments. Put behavioural contracts and design reasoning in documentation.
- Keep runtime dependencies minimal and justify each new dependency.
- Preserve the bounded image-processing and subject-access boundaries.
- Keep native computations deterministic and numerically stable, with a typed Python fallback.
- Treat the Blood kernel as an isolated specialist: validate its output, handle traps, and never make correctness depend on it.
- Add regression tests for behavioural changes.
- Run Ruff, mypy, pytest, Cargo formatting, Clippy, Rust tests, Blood check/test, and Alembic upgrades before changing the default branch.
- Do not add model output or diagnostic labels without independent clinical governance.
- Do not add user interface, user experience, or presentation code to this backend repository.

## Data policy

Do not add identifiable patient images, private health records, personal data, credentials, API tokens, or database dumps to commits, issues, pull requests, or test fixtures. Use synthetic fixtures or material with documented permissions.

## Release discipline

A version change must update Python package metadata, the package version, the Rust crate version, the Blood package version, the README, and the changelog together. CI validates code and builds artifacts; it must not create or push commits. Commits must use the repository owner identity and must not include bot or automated co-author trailers.

## Medical scope

The current software records technical image measurements only. Any future change affecting clinical interpretation requires a documented intended use, expert review, validation evidence, privacy review, and jurisdiction-specific regulatory assessment.
