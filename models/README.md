# Model artifact policy

No trained model weights are shipped with this repository.

## YOLO26 detection

The default `SCOPE_YOLO_MODEL_PATH=yolo26n.pt` uses the official general-purpose COCO model that Ultralytics downloads on first use. It detects general objects and is not a nail-disorder model.

For nail-specific detection, train or obtain a YOLO26 model with documented provenance and place the weight file in this directory, for example `models/nail-yolo26.pt`. Weight files in this directory are ignored by Git. Point `SCOPE_YOLO_MODEL_PATH` at the file and verify that the labels and confidence behaviour match the intended task.

## Clinical model registry

A future clinical model manifest must identify the model name and immutable version, relative artifact path and SHA-256 digest, intended use and excluded uses, training dataset identifiers and provenance, label definition and expert annotation process, internal and external evaluation datasets, patient-level split strategy, performance metrics with confidence intervals, calibration and abstention behaviour, subgroup evaluation and known limitations, model card and clinical review references, approval state and accountable reviewers.

The registry rejects absolute paths, prevents artifact path traversal outside the manifest directory, applies an artifact size limit, and streams the digest calculation.

A matching digest is an integrity check only. It does not grant clinical approval. Deployment remains blocked until an independent governance process exists and is implemented.
