# Clinical safety and intended use

## Intended use in this release

NailScope 0.1.0 is a research-stage technical backend. It accepts an image for integrity checks and records non-diagnostic observation metadata. It does not interpret clinical meaning.

The service must not be represented as:

- A diagnostic device or a substitute for a clinician.
- A tool that confirms or rules out infection, cancer, psoriasis, trauma, or another condition.
- A source of medication, treatment, or urgency instructions.
- A clinically validated model.

The API capability response explicitly reports that disease diagnosis and treatment recommendations are disabled.

## Why the boundary matters

A prospective 2026 study comparing general-purpose AI systems with medical experts for nail-disorder diagnosis reported low diagnostic reliability for the evaluated general-purpose systems. Its findings support specialist supervision and larger, clinically representative validation.

A 2026 review of AI-enabled nail-health research also highlights small datasets, retrospective designs, limited external validation, and gaps in representation across skin tones and nail morphologies.

These findings make it inappropriate to turn an unvalidated image classifier into a consumer-facing diagnostic endpoint.

## Minimum requirements before any model is enabled

1. Define a narrow intended-use statement and target population.
2. Build a dataset with documented provenance, lawful permissions, and expert-confirmed reference labels.
3. Separate training, tuning, and evaluation at the patient level to prevent leakage.
4. Measure performance by condition, site, camera type, skin tone, nail morphology, and image quality where appropriate.
5. Report sensitivity, specificity, predictive values, calibration, confidence intervals, and failure modes. Do not report accuracy alone.
6. Perform external validation on data collected independently of model development.
7. Establish abstention for low-quality, out-of-distribution, and uncertain cases.
8. Obtain review from qualified dermatology and clinical safety professionals.
9. Complete privacy, security, human-factors, and jurisdiction-specific regulatory assessments.
10. Define post-deployment monitoring, rollback, incident reporting, and model-change control.

## Image capture and dataset governance

A future capture protocol should specify lighting, focus, distance, orientation, nail coverage, background, camera metadata handling, and repeat-capture rules. Test the protocol across common mobile cameras rather than assuming one ideal setup.

Each training example should have a provenance record, annotation history, label confidence, reviewer qualifications, and permitted-use status. Publicly available images are not automatically licensed for redistribution or model training.

## Consent and privacy

The upload endpoint requires a processing-consent flag and consent-version string. This is a technical control, not a legal determination that consent is sufficient for every user or jurisdiction.

This release does not retain the source image. It stores an HMAC fingerprint and limited metadata. Production use still requires a privacy impact assessment, retention schedule, deletion workflow, access audit, and reviewed identity system. Special safeguards are required for minors and other vulnerable groups.

## Human review

Any later model output must be presented as a review aid with its intended use, input quality, limitations, uncertainty, model version, training-data summary, and validation evidence. A qualified clinician must independently interpret relevant findings.

## References

- [Human expertise or artificial intelligence? A prospective study on nail disorder diagnosis, npj Digital Medicine (2026)](https://www.nature.com/articles/s41746-026-02850-9)
- [Reimagining Nail Health: The Next Frontier in Dermatologic Innovation (2026)](https://www.sciencedirect.com/science/article/pii/S2667026726000858)
- [FDA Clinical Decision Support Software Guidance, January 2026](https://www.fda.gov/regulatory-information/search-fda-guidance-documents/clinical-decision-support-software)
