# API guide

The API prefix is `/v1`. Scope 0.1.7-eta exposes backend endpoints only and serves no user interface.

## Authentication

Observation routes require a JWT bearer token issued by a trusted identity provider. Scope validates the HS256 signature, issuer, audience, expiry, issued-at claim, subject, permitted role, and maximum token lifetime (`SCOPE_JWT_MAX_LIFETIME_SECONDS`, default 86400 seconds).

This release does not implement user registration, password reset, or token issuance. Production identity lifecycle remains the responsibility of a reviewed identity provider.

Failed authentication returns `401` with a `WWW-Authenticate: Bearer` header. A disallowed role returns `403`.

## Rate limiting

Requests are rate limited per client address using a token bucket. The default allows 120 requests per 60 seconds. Liveness checks are exempt. Accepted responses include `X-RateLimit-Limit` and `X-RateLimit-Remaining`. Rejected requests return `429` with `Retry-After` and the same limit headers. Disable or tune the limiter with `SCOPE_RATE_LIMIT_ENABLED`, `SCOPE_RATE_LIMIT_REQUESTS`, and `SCOPE_RATE_LIMIT_WINDOW_SECONDS`.

## Security headers

Responses include `X-Request-ID`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, `Cache-Control: no-store`, `Permissions-Policy`, `Cross-Origin-Opener-Policy`, `Cross-Origin-Resource-Policy`, and a restrictive `Content-Security-Policy`. Production adds `Strict-Transport-Security`.

## Health

~~~http
GET /v1/health/live
~~~

Returns process liveness, the active native compute engine, and YOLO26 detection status, for example:

~~~json
{
  "status": "ok",
  "native_compute": "rust",
  "detection_engine": "yolo26",
  "detection_model": "yolo26n.pt",
  "detection_status": "ready"
}
~~~

Possible native engine values are `rust` or `python_fallback`. Detection status values are `ready`, `disabled`, or `unavailable`.

~~~http
GET /v1/health/ready
~~~

Runs a database readiness query. It does not prove that future model-serving infrastructure is ready.

## Capabilities

~~~http
GET /v1/capabilities
~~~

Reports technical features, active native compute engine, `native_capabilities`, `detection_enabled`, `detection_engine`, `detection_model`, `detection_status`, `detection_reason`, `extended_cv_metrics`, `perceptual_hash_kernel`, rate-limiting state, analysis version, clinical model-registry state, and explicitly disabled diagnosis and treatment capabilities.

## Create an observation

~~~bash
curl -X POST "http://localhost:8000/v1/observations" \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -F "consent_to_processing=true" \
  -F "consent_version=scope-observation-consent-v1" \
  -F "site_code=left_thumb" \
  -F "file=@sample-image.jpg"
~~~

The response includes an observation ID, timestamp, anatomical site code, decoded image dimensions, technical capture metrics, quality signals, quality score, perceptual hash, analysis version, and YOLO26 detections.

Metric fields:

| Field | Meaning |
|---|---|
| `brightness_mean` | Mean Rec. 709 luminance on the analysis thumbnail, 0–255 |
| `contrast_stddev` | Standard deviation of luminance |
| `edge_strength_mean` | Mean Sobel gradient magnitude |
| `sharpness_laplacian` | Variance of the 4-neighbour Laplacian |
| `edge_density` | Fraction of interior pixels with gradient magnitude at least 32 |
| `colorfulness` | Hasler-Süsstrunk colourfulness statistic |
| `luminance_entropy` | Shannon entropy of the 256-bin luminance histogram, in bits |
| `shadow_clip_ratio` | Fraction of pixels with rounded luminance below 8 |
| `highlight_clip_ratio` | Fraction of pixels with rounded luminance above 247 |
| `quality_score` | Technical capture-quality score, 0–100 |
| `perceptual_hash` | 16 hexadecimal characters from a 64-bit dHash |
| `analysis_version` | Current pipeline identifier, `cv-3` |

Detection fields:

| Field | Meaning |
|---|---|
| `detections[].class_id` | Integer class identifier reported by the model |
| `detections[].class_name` | Class label from the model metadata |
| `detections[].confidence` | Detection confidence, 0–1 |
| `detections[].bbox` | Normalized `[x_min, y_min, x_max, y_max]` between 0 and 1 relative to the decoded image |

Detections are technical model outputs only. The default `yolo26n.pt` model is trained on COCO and does not detect nail conditions.

If `SCOPE_YOLO_ENABLED=true` and the model cannot load or process the image, the endpoint returns `503` with a safe error message. Use `/v1/health/live` or `/v1/capabilities` to inspect `detection_status` and `detection_reason`.

Quality signal values: `low_resolution`, `underexposed`, `overexposed`, `low_contrast`, `blurry`, `flat_texture`, `shadow_clipping`, `highlight_clipping`, and `uneven_illumination`. The gate is `basic_checks_passed` when no signal is present and `recapture_recommended` otherwise.

The filename and client MIME header are not trusted. Binary signatures are checked before decoding. Only JPEG, PNG, and WebP are accepted. Animated or multi-frame files, format mismatches, oversized files, and images above the decoded-pixel limit are rejected.

Each observation also stores a document of extended technical measurements: tone shape, histogram summaries, noise estimate, blockiness, corner statistics, LBP and GLCM texture features, hue statistics, and dHash/aHash descriptors. These values are technical capture heuristics only.

Original image bytes are not persisted.

## List observations

~~~http
GET /v1/observations?site_code=left_thumb&limit=50&offset=0
Authorization: Bearer YOUR_ACCESS_TOKEN
~~~

Only records associated with the authenticated token subject are returned.

## Site-specific timeline

~~~http
GET /v1/observations/timeline?site_code=left_thumb&limit=50
Authorization: Bearer YOUR_ACCESS_TOKEN
~~~

The timeline is sorted oldest to newest. `brightness_delta` and `contrast_delta` compare technical image properties between captures. `perceptual_distance` is the Hamming distance (0–64) between consecutive perceptual hashes. These are not medical progression scores.

## Read one observation

~~~http
GET /v1/observations/OBSERVATION_UUID
Authorization: Bearer YOUR_ACCESS_TOKEN
~~~

A record belonging to another subject is indistinguishable from a missing record and returns 404.
