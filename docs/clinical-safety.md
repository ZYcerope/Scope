# Clinical safety and intended use

## Intended use in 0.1.7-eta

Scope is a research-stage technical backend. It accepts an image for integrity checks, runs a YOLO26 object detector, computes computer-vision capture-quality metrics, records observation metadata, and supports a site-specific technical timeline.

It does not interpret clinical meaning.

The service must not be represented as a diagnostic device, a substitute for a qualified clinician, a tool that confirms or rules out a nail disorder, a source of medication or treatment instructions, or a clinically validated model.

The API capability response explicitly reports that disease diagnosis and treatment recommendations are disabled.

## Technical image signals and detections

Brightness, contrast, edge strength, sharpness, edge density, colourfulness, entropy, clipping ratios, exposure balance, perceptual distance, and the quality score describe image capture properties. They are not disease features and must not be converted into medical scores without a separate validated research protocol.

YOLO26 detections report object class, confidence, and a bounding box. The default `yolo26n.pt` model is a general COCO object detector, not a nail-disorder classifier. A custom nail-detection model would still output technical detections, not diagnoses, until it passes separate clinical validation.

A low-resolution, underexposed, overexposed, low-contrast, blurred, flat, clipped, or unevenly illuminated image can be marked for recapture. Passing these checks does not mean that the photograph is clinically adequate.

## Why caution is necessary

A 2026 prospective study comparing general-purpose AI systems with medical experts for nail-disorder diagnosis reported low diagnostic reliability for the evaluated general-purpose systems. A 2026 review of AI-enabled nail-health research also identified small datasets, limited external validation, and gaps in representation across skin tones and nail morphologies.

These findings make it inappropriate to expose an unvalidated classifier as a consumer-facing diagnostic endpoint.

## Requirements before any diagnostic model is enabled

1. Define a narrow intended-use statement and the target population.
2. Establish lawful data provenance and permitted-use records.
3. Obtain expert-confirmed reference labels and document reviewer qualifications.
4. Separate training, tuning, and evaluation at patient level.
5. Measure sensitivity, specificity, predictive values, calibration, confidence intervals, and failure modes.
6. Evaluate across clinically relevant subgroups and imaging conditions.
7. Perform external validation using independent data.
8. Define abstention for low-quality, uncertain, and out-of-distribution cases.
9. Obtain review from qualified dermatology and clinical safety professionals.
10. Complete privacy, security, human-factors, and jurisdiction-specific regulatory assessments.
11. Define monitoring, rollback, incident reporting, and model-change control.

## Consent and privacy

The observation endpoint requires a processing-consent flag and consent-version string. This is a technical control, not a legal determination that consent is sufficient in every jurisdiction.

This release does not retain source images. It stores a fingerprint, technical metadata, and detection results. Production use still requires a privacy impact assessment, retention schedule, deletion workflow, access audit, and reviewed identity system. Additional safeguards are necessary for minors and other vulnerable groups.

## Human review

Any future model output must disclose intended use, input quality, limitations, uncertainty, model version, training-data summary, and validation evidence. A qualified clinician must independently interpret any clinically relevant finding.

## References

- [Human expertise or artificial intelligence? A prospective study on nail disorder diagnosis, npj Digital Medicine (2026)](https://www.nature.com/articles/s41746-026-02850-9)
- [Reimagining Nail Health: The Next Frontier in Dermatologic Innovation (2026)](https://www.sciencedirect.com/science/article/pii/S2667026726000858)
- [FDA Clinical Decision Support Software Guidance, January 2026](https://www.fda.gov/regulatory-information/search-fda-guidance-documents/clinical-decision-support-software)
