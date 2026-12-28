# Data governance

## Current release

Scope 0.1.7-eta does not ship a nail-image dataset, does not retain original uploaded images, and does not train a model on user submissions.

The API stores a keyed image fingerprint, a subject-scoped 64-bit perceptual hash, technical metadata, and the YOLO26 detection list (class identifier, class name, confidence, normalized bounding box). The fingerprint key must remain separate from the database. Perceptual hashes and detections are approximate technical metadata; keep them scoped to the owning subject, and do not present them as clinical features or reversible identifiers.

## Model weights

No model weights are committed to the repository. The default `yolo26n.pt` is downloaded from Ultralytics at runtime and is a general COCO model. Custom nail-detection weights supplied through `SCOPE_YOLO_MODEL_PATH` must have documented provenance, a licence that permits the intended use, and a recorded checkpoint version. Model weights can contain memorized training data; treat them as sensitive artifacts and review them before distribution.

## Before adding a dataset

Every data collection must have a documented source and lawful basis for collection and use, a licence or permission record appropriate to its intended purpose, a distinction between public visibility and permission to train or redistribute, a de-identification and privacy review, capture metadata where available, a dataset version and immutable manifest, a subject-level split plan to prevent patient leakage, and a retention and deletion policy.

## Annotation controls

Clinical labels must be created or confirmed by appropriately qualified professionals. Store the label definition, evidence, reviewer role, annotation timestamp, adjudication history, and uncertainty. Do not infer a definitive diagnosis from a photo alone.

## Evaluation

Use patient-level separation. Reserve independent sites or collection periods for external validation. Report confidence intervals, calibration, subgroup performance, and failure cases. Accuracy alone is insufficient.

## Upload retention

A future image-storage feature requires a separate design review covering encryption, access control, retention periods, deletion, backup lifecycle, audit events, and breach response. It must not be enabled by simply adding a bucket URL to the environment.
