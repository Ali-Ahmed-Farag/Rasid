# OCR and PII Compatibility Findings

## DS-T-014 — Bidirectional Marks

Status: Open — cross-track review required.

The local Tesseract engine can emit U+200E (LRM)
and U+200F (RLM) in mixed Arabic-English OCR output.

The shared BD-92 normalization does not remove these marks.

### Reproduction

| Synthetic case | Redaction |
|---|---|
| Plain phone | PASS |
| Phone with embedded LRM | FAIL |
| Phone with embedded RLM | FAIL |
| Plain email | PASS |
| Email with embedded LRM | FAIL |
| Email with embedded RLM | FAIL |

### Required follow-up

- Coordinate normalization policy with DE and Backend.
- Add shared regression cases.
- Verify Python and .NET parity.
- Preserve raw OCR separately from processing text.
- Verify H-01 before enabling external OCR-derived processing.

No shared PII contract changes have been made.
Production acceptance remains pending.

## Interim DS fail-closed protection

The image pipeline rejects readable OCR containing U+200E or U+200F
before invoking text analysis, using the existing pii_scrub_failed
error code and HTTP 422 mapping.

Short OCR responses remain local and bypass analysis.

Synthetic English, Arabic, Egyptian Arabic and mixed-language
regressions verify that affected readable content does not reach
the injected analysis callback and consumes no analysis tokens.

This restriction may reject otherwise legitimate multilingual OCR.
It does not modify BD-92, remove Unicode marks, establish complete
PII detection, or prove Python/.NET parity.

The shared normalization policy and production H-01 acceptance
remain pending cross-track approval.
