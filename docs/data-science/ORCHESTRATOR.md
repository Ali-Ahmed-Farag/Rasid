# Analysis Orchestrator

Task DS-T-013 remains In progress.

## Implemented scope

- Sequential execution of four injected agent operations.
- Request-local outcomes and one shared token budget.
- A shared deadline prevents later operations after expiration.
- Ordinary agent failures remain available to later stages.
- Partial component results are retained when returned within the deadline.
- Privacy errors, throttling, invalid model output, cancellation and budget
  exhaustion propagate when raised by components.
- Final text and link responses are validated against the current contract.
- Response agent statuses must match recorded execution outcomes.
- Image orchestration runs an injected OCR adapter before text analysis.
- Fewer than five non-whitespace OCR code points bypass all four agents.
- Short OCR returns the established Unsure response with confidence zero.
- Full OCR text reaches analysis; internal response ocrText is capped at 20000.
- Writer failure produces no fabricated fallback response.

## Modules

| Module | Responsibility |
|---|---|
| agent_runner.py | Agent deadlines, outcomes and failure isolation |
| orchestrator.py | Sequential request-local stage coordination |
| text_pipeline.py | Text extraction, research and writer handoffs |
| link_pipeline.py | URL-only coordination and response validation |
| short_ocr.py | Established short-OCR bypass response |
| image_pipeline.py | OCR and analysis under a shared deadline |

## Verified evidence

Base revision ed70d63377573996e9a41058cef95a856460ff2f.

The locked Codespaces Docker runner passed 611 tests in 19.792 seconds.
There were no failures, errors or skips.
This checkpoint adds 58 methods to the preceding 553-test suite.
All three offline failure-detection checks passed.
Shared PII v1.0.0 passed all 40 cases through the DS gate.

Component tests exercise actual message analysis, link checking, research
and writer functions using fictional provider and retrieval substitutes.
Image integration uses an OCR substitute and the actual text pipeline.
Tests cover isolated failures, source citation handoff, budget accounting,
request separation, cancellation, response validation and short-OCR bypass.

## Remaining acceptance

Sequential order is an offline implementation choice.
PD-02 and PD-03 remain recorded dependencies with unresolved details.
No concurrent failure precedence or production scheduling policy is approved.

Threat Feed results currently contain source descriptors without evidence
text or finding details. Their conversion into writer evidence remains open.
Successful Threat Feed evidence-to-verdict integration is not established.

Production adapters, provider approval, source provenance, semantic support,
confidence calibration and automatic abstention remain outstanding.
General writer-failure behavior remains subject to OQ-19.
Public token-budget exhaustion behavior remains subject to OQ-30.

OCR engine selection, H-06 validation and temporary-file cleanup belong to
DS-T-014 and are not implemented by this coordinator.
Production routes, runtime dependency wiring, H-01 deployment enforcement
and Backend Completed integration remain unverified.

Callbacks are trusted local code. Prior outcomes contain mutable values.
Synchronous callbacks cannot be forcibly interrupted by these deadlines.
No new persistence or content logging is introduced in these modules.
Tests do not constitute a comprehensive production retention audit.
Shared case compatibility does not establish complete PII detection.

No public schema, error code or placeholder contract is changed.
DS-T-013 remains In progress.
