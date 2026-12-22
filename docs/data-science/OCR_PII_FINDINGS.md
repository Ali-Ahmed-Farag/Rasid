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
