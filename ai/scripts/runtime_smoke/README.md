# Offline Runtime Smoke Tests

These scripts verify the Rasid AI offline HTTP runtime.

They use synthetic inputs only and do not require external providers.

## Supported runtime modes

- offline-integration: current v1.0.0 contract.
- offline-bilingual-draft: experimental v1.1.0-draft contract.

## Scripts

| Script | Purpose |
|---|---|
| http_smoke.py | Health, text, link and authentication |
| generate_fixtures.py | Generate synthetic OCR images |
| ocr_http.py | Sequential real OCR HTTP verification |
| concurrent_ocr.py | Four concurrent OCR requests |
| upload_validation.py | Invalid and oversized uploads |
| fragmented_upload.py | Chunked multipart HTTP uploads |

## Execution requirements

- Run HTTP scripts inside a running runtime container.
- The service must listen on localhost port 8000.
- Set RASID_AI_RUNTIME_MODE and RASID_AI_SERVICE_KEY.
- Use a synthetic service key for local testing.
- Generate fixtures using the OCR test image with DejaVu fonts.
- Place generated fixtures at /tmp/rasid-rt08-fixtures.json
  inside the runtime container before OCR tests.

## Scope

These checks demonstrate offline HTTP integration, local OCR,
request validation and basic container isolation.

They do not establish production model quality, provider readiness,
production capacity or complete privacy compliance.
