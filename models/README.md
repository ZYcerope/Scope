# Model artifact policy

No trained model is shipped with this repository.

A future model manifest must identify the model name and immutable version, relative artifact path and SHA-256 digest, intended use and excluded uses, training dataset identifiers and provenance, label definition and expert annotation process, internal and external evaluation datasets, patient-level split strategy, performance metrics with confidence intervals, calibration and abstention behaviour, subgroup evaluation and known limitations, model card and clinical review references, approval state and accountable reviewers.

The current registry rejects absolute paths, prevents artifact path traversal outside the manifest directory, applies an artifact size limit, and streams the digest calculation.

A matching digest is an integrity check only. It does not grant clinical approval. Deployment remains blocked until an independent governance process exists and is implemented.
