# Agent service-error handling

## Implemented boundary

InvalidModelOutput extends ServiceError with the existing internal_error
code. It carries no raw model output or new public response field.

The LLM adapter raises it for malformed provider replies, invalid reported
usage, empty/non-string text and output-limit violations.
The message-output parser raises it for invalid structured extraction.
Token accounting is settled before the adapter raises its final error.

The message analyzer propagates this type, pii_scrub_failed and
rate_limited. Validated Retry-After guidance survives the agent boundary.
Cancellation and TokenBudgetExceeded retain their existing behavior.

## Current outcomes

| Condition | Current component outcome |
|---|---|
| Missing or failing scrubber | Propagated pii_scrub_failed before provider access |
| Provider 429 | Propagated rate_limited with safe optional Retry-After |
| Malformed model reply or extraction | Propagated InvalidModelOutput with internal_error |
| Ordinary message-provider connection failure | Isolated Failed result with ai_unavailable after the configured attempts |
| Malformed optional feed source | Isolated link-agent Failed result with internal_error |
| Optional feed timeout or unavailability | Existing isolated link-agent failure |
| Optional feed 429 | Existing conservative service-error propagation |

The existing HTTP handler maps propagated errors to 422, 429 and 500
and returns fixed messages. Invalid Retry-After is omitted.
No extra attempt is granted for malformed model output or throttling.

Optional-feed exceptions to 429 propagation require a written decision
from the relevant DS and Backend owners. This correction preserves the
existing behavior while making message analysis consistent with it.

## Verified tests

The locked Codespaces Linux run passed 357 tests without failures or skips.
The standard runner also passed its three failure-detection checks.

New fixture HTTP tests invoke the actual message/link components and
existing error handlers. They verify status, error schema, trace IDs,
headers, one content-free log record, attempt counts and token charges.
They cover valid, absent and invalid retry guidance, malformed replies,
malformed extraction and scrub failure.

A direct link-agent test confirms malformed optional-feed data remains
isolated. The fixtures add no production analysis endpoint.

Reproduce with:

```bash
bash ai/scripts/run_ci_tests.sh
```

## Remaining work and decisions

The orchestrator must decide whether a required dependency failure
prevents a valid result, preserve admissible evidence and enforce one
shared scan deadline and budget.

Concurrent failure precedence and optional-source policy need their
own integration tests and applicable contract decisions.
No universal fallback verdict is selected by these component changes.

Actual provider adapters, real DE rules and parity, production routes
and evaluation remain with their owning tasks.
Public behavior for token-budget exhaustion remains pending OQ-30.
No new error code, OpenAPI version or team approval is introduced.
