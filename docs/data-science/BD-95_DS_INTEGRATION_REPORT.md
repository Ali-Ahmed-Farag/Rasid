# BD-95 Data Science Integration Report

## Implementation

- Shared PII patterns upgraded to version 1.2.0.
- DE normalization and original-offset mapping reused.
- No independent DS normalization implementation introduced.
- Temporary Unicode rejection relaxed only for trusted shared scrubbers.
- Text and OCR analysis callbacks receive scrubbed content.
- Unprotected URL paths retain defensive rejection.
- Shared scrubber failures prevent downstream provider calls.

## Verification

| Check | Result |
|---|---|
| Targeted regression | 26 test methods completed successfully |
| Full regression | 1136 test methods completed successfully |
| Shared PII contract cases | 68/68 |
| Multilingual marked-email cases | 88/88 |
| External boundary scenarios | 352/352 |
| Representative OCR cases | 100 |
| Affected OCR cases | 27/27 |
| Arabic affected cases | 3/3 |
| Egyptian Arabic affected cases | 4/4 |
| Mixed-language affected cases | 20/20 |
| OCR outputs changed by scrubbing | 8 |

## Evidence

- evidence/bd95-final-regression.log
- evidence/bd95-ocr-privacy-summary.json

## Limitations and residual risks

- External providers were mocked; live integration is not established.
- OCR evaluation used synthetic representative cases.
- Known shared PII detection gaps remain outside BD-95 coverage.
- URL paths without shared PII retain fail-closed rejection.
- Percent-encoded URL and redirect privacy coverage requires further verification.
- Production message extraction is not wired into the current runtime.
- Pre-scrubbing may affect future local phone and link extraction.
- Raw OCR remains restricted to the existing internal response contract.
- Production extraction compatibility must be verified before activation.
- H-01 final acceptance and formal CHG/X13 approval remain pending.

## Delivery status

Implementation and local verification completed.
Commit, push, CI and cross-track review remain pending.
No merge or formal acceptance is authorized by this report.
