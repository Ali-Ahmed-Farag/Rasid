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

- ../evidence/privacy/bd95-final-regression.log
- ../evidence/privacy/bd95-ocr-privacy-summary.json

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

## RLM-Adjacent URL Follow-up — 2026-12-26

### Scope

Backend requested regression coverage for U+200F (RLM)
immediately before or after a URL embedded in ordinary text.

Message link extraction now removes trailing RLM characters
from extracted URL tokens as surrounding text formatting.
This does not introduce separate DE PII normalization.

Internal RLM characters in the tested URL host, path and
query positions remain rejected before URL fetching or
threat-feed lookup. Direct marked URL inputs remain rejected.

### Verification

- RLM regression: 7/7 test methods passed.
- Full DS regression: 1143/1143 test methods passed.
- Shared PII parity: 68/68 passed in Step 448.3.
- Adjacent RLM message analysis: 32 scenarios passed.
- Link checker integration: 12 scenarios passed.
- Full text pipeline: 24 adjacent RLM scenarios passed.
- Full text pipeline: 12 internal RLM rejection scenarios passed.
- Arabic, Egyptian Arabic, English and mixed-language coverage.
- Git diff validation passed.

### Limitations and open follow-ups

External LLM, HTTP transport and threat-feed services were
mocked. The writer remains an integration-only adapter.

Trailing RLM interpretation is an extraction policy decision
requiring Backend review because an intentional trailing
URL character may be interpreted as surrounding formatting.

Percent-encoded URL and redirect privacy coverage remain open.
The tests do not establish universal URL normalization safety.

Previously documented production extraction compatibility
and shared PII limitations remain open.

### Approval and merge status

PR #163 remains open for coordinated integration review.
The new commit requires fresh Backend, DE and DS CI results.

X-13 scope: C-DE-01..07, BD-90..95, patternsVersion 1.2.0.

Formal X-13 approval must be recorded by the responsible
track owners before merge. The branch must be refreshed
from main and CI verified again before merge.

X-12, H-01, production readiness and final DS task closure
are not implied by this follow-up.


## Backend-requested Unicode link boundary correction

Date: 2026-12-27
Related PR: #163

Backend requested extending the previous RLM-only
correction to all 22 shared blocked Unicode marks.

Implementation:

- Reuse the existing BLOCKED_MARKS definition.
- Remove blocked marks only from the trailing boundary
  of locally extracted URLs.
- Preserve internal marks for fail-closed rejection.
- Preserve direct URL input protection.
- Preserve clean URLs and existing API contracts.
- Verify DS/DE Unicode mark-set parity.
- Explicitly cover U+200E and U+2069.
- Cover mixed trailing-mark sequences.

Local locked Linux verification:

- Full DS regression: 1161/1161 passed.
- Shared PII parity: 68/68 passed.
- Real local OCR integration: 10/10 passed.
- Dependency consistency: passed.
- Adjacent-mark pipeline: 528/528 scenarios.
- Internal-mark pipeline: 264/264 scenarios.
- Network boundary: 110/110 scenarios.
- Total expanded scenarios: 902/902.

The suite includes eight new boundary test methods,
three new expanded pipeline test methods and seven
inherited regression test executions.

External provider and network boundaries use mocks.
The results do not establish production readiness.

Known PII gaps are consolidated in
H01_KNOWN_PII_GAPS.md.

Backend communicated X-13 approval across Backend,
Data Engineering and Data Science, with formal
recording planned in v1.2.5.

The updated implementation remains subject to
Backend review and GitHub CI on the new commit.

H-01, percent-encoded URL privacy and redirect
privacy remain open.

No merge or formal task closure is recorded here.
