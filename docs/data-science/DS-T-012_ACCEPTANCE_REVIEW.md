# DS-T-012 — Verdict Writer Acceptance Review

Owner: Amr Nabil — Data Science
Date: 2026-12-26
Service: rasid-ai
Source commit: 5e47b829beeba7e5699212fce4c1c34edf42c75d

Status: Technical regression passed.
Formal acceptance remains pending.

## 1. Implementation history — Historical

- PR #86: verdict validation and evidence binding.
- PR #99: offline writer invocation and integration.
- Both implementation PRs are merged.

The historical acceptance record predates the
merged writer invocation checkpoint.

## 2. Verified implementation — Historical

- Registered writer prompt.
- Existing LLM adapter integration.
- Scrub-gated input and evidence processing.
- Recognized embedded URL redaction.
- Request-bound evidence snapshots.
- Strict structured verdict parsing.
- Existing response contract validation.
- Confidence and category constraints.
- Existing-source citation resolution.
- Explicit reason-support policy.
- Explicit evidence-sufficiency policy.
- Insufficient-evidence rejection.
- Explicit Unsure verdict support.
- Output privacy validation.
- Shared token budget and bounded retries.
- Deadline enforcement.
- Separate inactive bilingual writer path.

## 3. Verification — Historical

- Verdict Writer and related test group: 96/96 passed.
- Combined focused regression: 510/510 passed.
- Full regression: 1110/1110 passed.
- Shared PII v1.1.0: 56/56 passed.
- No failures, errors or skips.

## 4. Remaining acceptance — Historical

- OQ-12, OQ-13 and OQ-19 decisions.
- Approved semantic reason-support policy.
- Approved evidence-sufficiency policy.
- Confidence calibration.
- Automatic abstention behavior.
- Approved writer-failure fallback.
- Actual provider and tokenizer integration.
- H-01 final privacy acceptance.
- Summary factuality evaluation.
- Arabic and Egyptian Arabic explanation quality.
- English and mixed-language evaluation.
- Applicable X-12 bilingual approval.
- Backend Completed integration.

## 5. Limitations — Historical

Explicit Unsure support exists.

Insufficient evidence can reject a proposed verdict.

Automatic replacement wording, confidence and
production fallback behavior remain unresolved.

Schema-valid explanations are not necessarily true.

Injected policy callbacks do not establish
semantic support or confidence calibration.

No real provider-based verdict quality evaluation
was performed in this review.

DS-T-012 remains In Progress.

## 6. Evidence — Historical

- VERDICT_WRITER.md
- AGENT_ERROR_HANDLING.md
- evidence/ds-t-010-013-acceptance-summary.txt


## Backend decision update

Decision date: 2026-12-30

Reviewer: Mohamed — Backend

PR: #171

Earlier Shared PII 1.1.0 evidence is historical.

The current Shared PII integration baseline is 1.2.0
following BD-95 and X-13 integration through PR #163.

Backend decision: v1 policy approved subject to
implementation and successful verification.

### OQ-12 — Confidence

- Confidence must remain within the existing contract range.
- Confidence is an uncalibrated estimate.
- Confidence cannot independently establish verdict support.
- Unsure uses confidence zero and category null.
- Final calibration remains an independent follow-up.

### OQ-13 — Evidence support and abstention

Every retained reason must reference valid evidence
or an indicator identifier from the same request snapshot.

Request-local identifier binding establishes structural
support only. Semantic entailment remains unverified.

Unsupported reasons must be removed.

Evidence sufficiency must be reassessed after filtering.

A non-Unsure verdict requires sufficient evidence
and at least one retained supported reason.

Insufficient evidence or unresolved material conflicts
produce a successful abstention response:

- HTTP 200.
- verdict: Unsure.
- category: null.
- confidence: 0.
- reasons: empty.
- sources: empty.

Whenever evidence is insufficient or any reason is removed,
the summary must be replaced with a trusted fixed template.

The bilingual draft requires fixed Arabic and English
templates. Writer-generated summary content must not
survive these fallback paths.

Retrieval top-k, filtering and production score thresholds
remain separate DS and DE decisions.

### OQ-19 — Writer failure

Technical failures must preserve their service errors:

- Provider unavailability: 503 ai_unavailable.
- Timeout: 504 ai_timeout.
- Invalid output after permitted attempts: 500 internal_error.
- Provider throttling: 429 rate_limited.
- PII scrubbing failure: existing pii_scrub_failed contract.

Technical failures must never be converted to a successful
Unsure response.

Backend maps 429 and 503 to ai_unavailable and maps
504 to ai_timeout.

### Writer execution status

- Succeeded when execution completed successfully,
  including a successful Unsure result.
- Skipped when the writer was not invoked because
  no evidence was available.
- Technical failures propagate service errors.

### Closure condition

Implementation, focused regression and successful
official CI are required before v1 technical completion.

Real provider evaluation, semantic quality verification,
confidence calibration and production retrieval thresholds
remain separate obligations.

Status: In Progress pending policy implementation
and verification.


### Approval boundaries

No external provider activation, H-01, H-04, H-05,
H-06, X-12 closure, final model quality acceptance
or production readiness is implied.


## Implemented v1 writer policies

Verification date: 2026-12-30

Implementation commit: 415d030a0f852e2c2d19d380dc1b9de97f5b670e

Backend-approved v1 policy implementation for
OQ-12, OQ-13 and OQ-19.

### Confidence and abstention

- Validate confidence against the existing contract.
- Preserve valid confidence for supported decisive verdicts.
- Normalize Unsure confidence to zero.
- Set category to null during abstention.
- Return empty reasons and sources during abstention.
- Preserve the existing OpenAPI response structure.

Confidence remains uncalibrated.

### Structural evidence support

- Preserve request-bound evidence snapshots.
- Validate evidence references against the current snapshot.
- Evaluate reasons independently.
- Remove unsupported reasons.
- Remove unsupported bilingual reason pairs.
- Reassess sufficiency using evidence referenced by retained reasons.
- Rebuild public source attribution after filtering.
- Prevent removed evidence from supplying retained citations.

Evidence references provide structural support.

Semantic entailment and factual correctness remain
unverified and require separate evaluation.

### Summary protection

A trusted fixed summary replaces writer-generated wording
when evidence is insufficient or any reason is removed.

The active response uses a fixed Arabic template.
The inactive bilingual draft uses Arabic and English templates.

No bilingual production activation is implied.

### Writer execution

| Scenario | Writer status | Result |
|---|---|---|
| Valid supported execution | Succeeded | Validated verdict |
| Executed but insufficient evidence | Succeeded | Unsure |
| No available research evidence | Skipped | Local Unsure |
| Technical failure | Error propagation | Existing service error |

The no-evidence path avoids writer provider calls
and writer token charges.

Technical failures remain distinct from evidence insufficiency.

### Benchmark reconciliation

The synthetic benchmark now accepts validated local
abstention responses with a skipped writer.

Expected offline provider call counts without evidence:

- Text: one Message Analyzer call.
- Link: zero provider calls.
- Image: one Message Analyzer call.

Accounting remains consistent with actual synthetic
provider usage.

The benchmark does not establish production latency,
real tokenizer costs or semantic quality.

### Verification evidence

- Bilingual benchmark: 9/9 passed.
- Focused regression: 295/295 passed.
- Full Docker main suite: 1165 tests.
- Passed: 1152.
- ONNX-dependent skipped tests: 13.
- Real OCR integration: 10/10 passed.
- Failures: zero.
- Errors: zero.

The benchmark group is included in the focused regression.

The 13 skipped tests remain a coverage follow-up
before production acceptance.

### Current disposition

Backend-approved implementation requirements have
been implemented and locally verified.

Official GitHub CI and final consolidated PR verification
remain required before recording final task closure.

No confidence calibration, real provider quality acceptance,
production retrieval threshold approval, H-01, H-04,
H-05, H-06, X-12 or production readiness is implied.
