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

## Interim policy verification with shared PII v1.1.0

All 12 shared PII integration test methods passed.

The verification used the actual DE Python implementation,
not a mocked scrubber.

Coverage:

- Existing shared contract cases remain compatible.
- Unmarked English, Arabic and mixed-language email samples
  are successfully redacted.
- All 22 Backend-listed Unicode marks are rejected at every
  insertion position in the multilingual email samples.
- Marked non-PII samples are rejected under the interim policy.
- Privacy errors do not expose the synthetic email value.
- Existing initialization and logging regressions pass.

The interim policy deliberately rejects affected non-PII text.
This availability limitation remains until the approved shared
normalization policy is integrated.

These results do not establish complete PII detection,
Python/.NET parity or final H-01 acceptance.

## Interim external processing boundary verification

Status: Implemented and locally verified.

Added defensive Unicode guards before:

- Text pipeline agent execution.
- Link pipeline agent execution.
- Threat Feed provider lookup.

Added five dedicated boundary test methods covering:

- Fact Check provider invocation.
- Embedding and retrieval invocation.
- Threat Feed provider invocation.
- Text pipeline agent invocation.
- Link pipeline agent invocation.

All 22 Backend-listed Unicode code points are covered.
English, Arabic and mixed-language text samples are included.

Results:

- Dedicated boundary tests: 5 passed.
- Existing regression tests: 55 passed.
- Total test methods: 60 passed.
- External calls for tested affected inputs: zero.
- Token budget consumption for tested rejected pipelines: zero.

Tests used offline injected provider substitutes.
No external provider credentials or network access were required.

The interim policy is intentionally restrictive and does not
implement the proposed shared detection-only normalization.

Encoded URL representations and other transformations are not
established as covered by these literal Unicode tests.

Production provider enforcement, shared PII v1.2.0 integration,
Python/.NET parity and formal H-01 acceptance remain pending.

## Backend review and conditional merge approval — PR #145

Backend approved merging PR #145 while keeping DS-T-014
In Progress.

### Interim Unicode privacy restriction

The current Unicode fail-closed policy is temporary.

Affected analysis requests fail entirely with HTTP 422
and error code pii_scrub_failed. The impact is not limited
to preventing external provider calls; it also affects
successful end-to-end analysis and Backend integration.

The representative synthetic evaluation identified
27 affected OCR outputs out of 80 text images, including
all 20 mixed-language outputs.

These are affected extraction outputs, not measured
end-to-end HTTP rejection counts.

Production acceptance remains blocked pending BD-95.

### Required follow-up after BD-95

- Integrate the approved Shared PII v1.2.0 implementation.
- Remove temporary rejection for inputs safely covered
  by the approved shared normalization solution.
- Preserve fail-closed behavior for unresolved privacy risks.
- Repeat affected OCR and integration regression cases.
- Verify Python/.NET parity.
- Perform target Compose/VPS verification during G9.

### Approval scope

Backend merge approval does not constitute approval of:

- H-01 privacy acceptance.
- H-06 image processing acceptance.
- OCR quality acceptance criteria.
- Production deployment readiness.
- Official DS-T-014 completion.

Historical task status at this checkpoint: In Progress.


## Current disposition — 2026-12-30

DS-T-014 is Complete (v1 technical).

Prior findings and evaluation checkpoints remain historical
evidence and are preserved.

OCR recognition errors may distort PII and prevent detection
by Shared PII patterns.

This limitation remains open under H-01.

Raw OCR logging and persistence remain prohibited.
Shared PII v1.2.0 and fail-closed behavior are required
before any external use.

No formal H-01 or production privacy approval is implied.
