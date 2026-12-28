# API guide

The API prefix is /v1.

## Authentication

Observation routes require a JWT bearer token issued by a trusted identity provider. The verifier checks the HS256 signature, issuer, audience, expiry, issued-at claim, subject, and permitted role.

The current release does not implement user registration, password reset, or token issuance. Do not create a production token service by copying a development shortcut into the API.

## Health

~~~http
GET /v1/health/live
~~~

Returns process liveness. It does not prove that the database or a future inference worker is ready.

## Capabilities

~~~http
GET /v1/capabilities
~~~

Returns enabled technical features and explicitly reports that disease diagnosis and treatment recommendations are disabled.

## Create an observation

~~~bash
curl -X POST "http://localhost:8000/v1/observations" \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -F "consent_to_processing=true" \
  -F "consent_version=observation-consent-v1" \
  -F "file=@sample-nail-image.jpg"
~~~

The response contains an observation ID, timestamp, image format, dimensions, and a technical quality gate. It does not contain a disease label or diagnosis.

The upload endpoint checks the decoded file format rather than trusting the filename or client content-type header. Original image bytes are not stored by this release.

## List observations

~~~http
GET /v1/observations?limit=50&offset=0
Authorization: Bearer YOUR_ACCESS_TOKEN
~~~

Only records associated with the authenticated token subject are returned.

## Read one observation

~~~http
GET /v1/observations/OBSERVATION_UUID
Authorization: Bearer YOUR_ACCESS_TOKEN
~~~

A record belonging to another subject is indistinguishable from a missing record and returns 404.
