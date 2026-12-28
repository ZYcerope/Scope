# API guide

The API prefix is /v1.

## Authentication

Observation routes require a JWT bearer token issued by a trusted identity provider. Scope validates the HS256 signature, issuer, audience, expiry, issued-at claim, subject, and permitted role.

This release does not implement user registration, password reset, or token issuance. Production identity lifecycle remains the responsibility of a reviewed identity provider.

## Health

~~~http
GET /v1/health/live
~~~

Returns process liveness.

~~~http
GET /v1/health/ready
~~~

Runs a database readiness query. It does not prove that future model-serving infrastructure is ready.

## Capabilities

~~~http
GET /v1/capabilities
~~~

Reports technical features, current model-registry state, and explicitly disabled diagnosis and treatment capabilities.

## Create an observation

~~~bash
curl -X POST "http://localhost:8000/v1/observations" \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -F "consent_to_processing=true" \
  -F "consent_version=scope-observation-consent-v1" \
  -F "site_code=left_thumb" \
  -F "file=@sample-image.jpg"
~~~

The response includes an observation ID, timestamp, anatomical site code, decoded image dimensions, technical brightness/contrast/edge values, quality signals, and quality gate.

The filename and client MIME header are not trusted. Only JPEG, PNG, and WebP are accepted. Animated files, oversized files, and images above the decoded-pixel limit are rejected.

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

The timeline is sorted oldest to newest. Brightness and contrast deltas compare technical image properties between captures. They are not medical progression scores.

## Read one observation

~~~http
GET /v1/observations/OBSERVATION_UUID
Authorization: Bearer YOUR_ACCESS_TOKEN
~~~

A record belonging to another subject is indistinguishable from a missing record and returns 404.
