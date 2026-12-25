# Rasid AI - Backend Integration Guide

## 1. Delivery Status

The rasid-ai service provides a Docker-based offline HTTP runtime
for Backend integration testing.

Supported capabilities:

- Text, link and image HTTP endpoints.
- Arabic, English and mixed-language input.
- Local Arabic and English Tesseract OCR.
- Service authentication and request correlation.
- Request validation and structured error responses.
- Current single-language response contract.
- Experimental bilingual response contract.

This delivery is not a production AI analysis service.

## 2. Contract Versions

| Mode | Contract | Status |
|---|---|---|
| offline-integration | v1.0.0 | Current integration contract |
| offline-bilingual-draft | v1.1.0-draft | Experimental |

Current contract:

    ai/openapi.yaml

Current response fixtures:

    ai/stub-responses/

Experimental bilingual contract:

    ai/drafts/1.1.0-draft/openapi.yaml

Experimental response fixtures:

    ai/drafts/1.1.0-draft/stub-responses/

Runtime mode is selected at container startup.
No request language flag or language header is required.

The bilingual draft does not replace the current contract.
Production activation requires measurement and team approval.

## 3. Build the Runtime Image

From the repository root:

    docker build -f ai/Dockerfile -t rasid-ai:offline ai

The image includes Python 3.11, locked runtime dependencies,
Tesseract OCR and Arabic and English language data.

## 4. Start the Offline Runtime

Create a dedicated internal Docker network:

    docker network create --internal rasid-integration

Configure a temporary integration key:

    export RASID_AI_SERVICE_KEY="$(python3 -c 'import secrets; print(secrets.token_hex(32))')"
    export RASID_AI_RUNTIME_MODE=offline-integration

Start the service:

    docker run -d \
      --name rasid-ai \
      --network rasid-integration \
      --init \
      --read-only \
      --tmpfs /tmp:rw,noexec,nosuid,size=64m \
      --cap-drop ALL \
      --security-opt no-new-privileges \
      --memory 768m \
      --cpus 1 \
      --pids-limit 64 \
      -e RASID_AI_RUNTIME_MODE \
      -e RASID_AI_SERVICE_KEY \
      rasid-ai:offline

Use unused container and network names.
Do not publish port 8000 publicly.

Connect the Backend test container to the same network.
Configure both services with the same integration key.

Resource limits are provisional integration settings,
not approved production requirements.

## 5. Backend Configuration

Base URL:

    http://rasid-ai:8000

Configure Backend AiOptions.ServiceKey with the same value
provided to rasid-ai through RASID_AI_SERVICE_KEY.

Existing Backend defaults:

- Text timeout: 25 seconds.
- Image timeout: 80 seconds.
- Health timeout: 5 seconds.

Runtime analysis budgets are 20 seconds for text/link
and 70 seconds for images.

Request reading has a separate timeout of up to 5 seconds.
End-to-end timeout alignment requires further verification.

Never commit populated environment files or service keys.

## 6. HTTP Endpoints

| Method | Endpoint | Request |
|---|---|---|
| GET | /v1/health | No body |
| POST | /v1/analyze/text | JSON content |
| POST | /v1/analyze/link | JSON url |
| POST | /v1/analyze/image | Multipart file |

Analysis requests require X-Service-Key.
X-Request-Id is an optional UUID for request correlation.

The Backend gateway already supplies both headers.

### Text Request

    {"content": "Synthetic integration test"}

### Link Request

    {"url": "https://example.org"}

### Image Request

- Multipart field: file.
- Supported media types: JPEG, PNG and WebP.
- Maximum file size: 10 MiB.
- Maximum image side: 4096 pixels.
- Maximum image pixels: 16000000.
- Animated images are rejected.

## 7. Offline Response Behavior

The offline runtime returns Unsure rather than inventing
a semantic verdict.

Expected response characteristics:

- verdict: Unsure
- category: null
- confidence: 0
- reasons: empty array
- sources: empty array

The current contract returns a string summary.
The bilingual draft returns a summary object with ar and en.

Real local OCR is available.
Semantic analysis and external providers are disabled.

Health intentionally returns degraded.
The activeModel value identifies the offline runtime mode,
not a loaded production embedding model.

## 8. Error Handling

| HTTP Status | Meaning |
|---|---|
| 400 | Invalid request |
| 401 | Missing or invalid service authentication |
| 413 | Payload too large |
| 415 | Unsupported media type |
| 422 | Unsupported image or PII gate failure |
| 429 | Rate limited |
| 500 | Internal error |
| 503 | AI unavailable |
| 504 | AI timeout |

See the OpenAPI contract for authoritative response schemas.

Production-only failure paths are not all exercised by
the offline runtime.

Backend HTTP error mapping was reviewed without modifying
Backend source code.

## 9. Verification Evidence

Evidence directory:

    docs/data-science/evidence/

Reproducible smoke tests:

    ai/scripts/runtime_smoke/

Recorded verification:

- Final CI after runtime logging changes and upstream synchronization: 870 passing tests.
- Shared PII reference checks: 56/56.
- Sequential real OCR HTTP checks: 16/16.
- Concurrent OCR HTTP checks: 8/8.
- Upload validation checks: 8/8.
- Fragmented multipart HTTP checks: 8/8.
- Private Docker network checks: 14/14.
- Non-root execution verified.
- Read-only filesystem verified.
- No observed OOM events during recorded runtime tests.

Private network tests use a separate Python HTTP client
and the Backend-compatible service address.

Actual C# Backend integration remains to be verified.

## 10. Model Quality Report Contract

The DS-T-017 draft JSON Schema is delivered separately
through Pull Request #127.

    ai/contracts/model-quality-report.schema.json

The pull request includes synthetic example reports
and schema validation tests.

Examples are not measured model quality results.
The schema remains subject to Backend review and H-07 approval.

## 11. Outstanding Production Dependencies

- H-01 production PII gate compliance.
- Approved LLM provider and external processing permissions.
- Production retrieval and embedding model integration.
- Approved external fact-check provider.
- Verdict policy and evidence sufficiency decisions.
- Bilingual contract measurement and activation approval.
- Production VPS latency, token and resource benchmarks.
- Actual model quality evaluation.
- Backend end-to-end integration testing.

## 12. Integration Acceptance

This delivery enables Backend integration testing of
HTTP connectivity, request serialization, response parsing,
authentication, local OCR and error handling.

It does not establish production readiness or authorize
processing real user data.

Use synthetic inputs until outstanding privacy and
production requirements are satisfied.
