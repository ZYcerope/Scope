# Model artifact policy

No trained model is shipped with this repository.

A future model manifest must identify:

- Model name and immutable version.
- Artifact path and SHA-256 digest.
- Intended use and excluded uses.
- Training dataset identifiers and provenance.
- Label definition and expert annotation process.
- Internal and external evaluation datasets.
- Patient-level split strategy.
- Performance metrics with confidence intervals.
- Calibration and abstention behaviour.
- Subgroup evaluation and known limitations.
- Model card and clinical review references.
- Approval state and accountable reviewers.

The current registry treats an artifact digest match as an integrity check only. It does not grant clinical approval. Deployment remains blocked until a separate governance process exists and is implemented.
