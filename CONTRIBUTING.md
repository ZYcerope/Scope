# Contributing

## Scope

Contributions should improve correctness, reliability, privacy, security, reproducibility, or documentation. Large abstractions and new dependencies need a clear technical reason.

## Code standards

- Keep HTTP transport, domain logic, services, persistence, and compute boundaries separate.
- Use typed interfaces and small functions with explicit responsibilities.
- Do not add inline code comments. Put behavioural contracts and design reasoning in documentation.
- Do not invent model outputs or diagnostic labels.
- Keep optional ML, Rust, and Blood toolchains out of the minimum API installation.
- Add regression tests for changed behaviour.
- Run Ruff, mypy, and pytest before opening a pull request.
- Run the Rust and Blood verification workflows when their code changes.

## Medical data

Do not add identifiable patient images, private health records, or credentials to commits, issues, pull requests, or test fixtures. Use synthetic fixtures or material with documented permissions.

## Pull requests

Describe the problem, design choice, relevant trade-offs, tests run, security implications, and any change to intended use. Changes that affect clinical output require domain-expert and safety review before being considered deployable.
