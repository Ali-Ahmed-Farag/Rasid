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

## Backend-proposed BD-95 / CHG

Backend confirmed that the issue extends beyond LRM and RLM.

Proposed detection-only normalization:

- U+00AD and U+061C.
- U+200B through U+200F.
- U+202A through U+202E.
- U+2060 through U+2064.
- U+2066 through U+2069.
- U+FEFF.

The proposed shared implementation must replace matched spans in
the original text using an offset map and preserve unmatched text
exactly. The proposed patternsVersion is 1.2.0.

Required shared regressions cover Arabic and English phone numbers,
international phones, emails, national IDs, cards, adjacent marks,
and marked text without PII.

Backend agreed to interim fail-closed protection for the full list.

DS implements the interim restriction at the image analysis and
shared PII gate boundaries, including scrubber output validation.

This is a conservative rejection policy, not detection-only
normalization. Legitimate multilingual content may be rejected.

The existing shared contract remains at version 1.1.0.

DE approval, shared Python implementation, X-13 authorization,
Python/.NET parity and production acceptance remain pending.

H-01 and DS-T-014 must remain open until the shared solution is
merged and parity succeeds.
