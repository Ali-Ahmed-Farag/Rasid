# LLM Adapter Components

Task: DS-T-008. Status: In progress.

## Implemented scope

- Inject a provider-neutral client without choosing a provider/model/endpoint.
- Scrub content before token counting or a provider call.
- Expose only text and maximum output tokens at the client boundary.
- Reserve input-plus-output capacity from one caller-supplied scan budget.
- Reconcile confirmed input/output usage after each attempt.
- Conservatively retain the full reservation when usage is unknown.
  This implementation policy requires verification with the selected provider.
- Charge usage overruns in full and fail with internal_error.
- Map timeouts to ai_timeout, connection/server failures to ai_unavailable,
  throttling to rate_limited and malformed output to internal_error.
- Preserve cancellation and account for unknown usage.
- Bound retries to zero or one, sharing a total deadline and token budget.
- Require explicit retryable codes. No production retry policy is selected.
- Propagate validated Retry-After delay-seconds or HTTP dates on 429 only.
- Rate-limited retries are unsupported; 429 is propagated immediately.
- Provide a scripted offline StubLlmClient that retains no request text.
- Hide reply content from repr and emit no provider/content logs.

## Verification evidence

Final Windows/Python 3.11.8: 254 tests discovered, 253 passed and one POSIX-only
live-server test skipped. pip check passed.

Independent earlier review archive on Linux/Python 3.12.16: all 252 tests
passed using requirements-test.lock.txt. pip check passed.

Review then identified that single-attempt timeout accounting excluded
synchronous preprocessing. The adapter now checks the remaining deadline
before reserving tokens or calling the provider. Two regression tests verify
that expired scrub/token-count time prevents the provider call.
The final Windows run includes this correction; no Linux rerun is claimed.

## Integration boundaries and outstanding decisions

- OQ-01/25/30 and TD-SP-03 remain unresolved as recorded in the plan.
- No actual provider, model, SDK, credentials or network endpoint is selected.
- Concrete provider construction from environment settings remains pending.
- Provider retention/training/location/disclosure approval remains required.
- DE patterns/cases and real scrub verification remain required under H-01.
- A fake scrubber in tests does not establish real PII removal.
- The real token counter must include all provider-added instructions and
  wrappers. Real tokenizer accuracy and output-limit enforcement are unverified.
- The orchestrator must share one ScanTokenBudget across all LLM calls in a scan.
- TokenBudgetExceeded is an internal signal. No public exhaustion behavior is
  selected; OQ-30 blocks production handling of that case.
- Synchronous scrubbing/token counting cannot be preempted by asyncio deadlines.
  Runtime resource and deadline measurements remain pending.
- Structured agent-output validation belongs to the owning agent/schema layers.
- Production analysis/orchestrator routes are not wired yet.
- B1 decisions remain provisional pending X-12.

## 2026-12-19 shared service-error update

See ../agents/AGENT_ERROR_HANDLING.md and the dated progress record for the
357-test locked Linux run and current error classification.
This update supersedes earlier isolation of malformed model output.
Ordinary optional failures retain their existing isolation behavior.
The task remains In progress.
