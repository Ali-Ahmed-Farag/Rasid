# Rasid AI Logging Policy

## Decision status

Implements the content-free logging baseline in DS-T-003.
B1 decisions remain provisional pending X-12.
No new monitoring service is introduced.

## Allowed request metadata

The current formatter emits timestamp, level, service and version.
It includes traceId only when supplied as a UUID object.
It includes endpoint only for the four established route templates.
It includes latencyMs only when finite and nonnegative.

Version must come from trusted service release metadata.
Never populate it from request data.

## Excluded content

The formatter never reads the raw log message or arguments.
It ignores exception text, stack text and arbitrary extra fields.
Do not log request bodies, OCR, images, PII, credentials, raw URLs,
queries, individual verdicts or categories.

The formatter is an additional control. Application code must still
avoid sending sensitive content to logging APIs.

## Server logging

Configure logging before starting Uvicorn.
Use the same configuration when starting the server so Uvicorn does
not replace it with its default configuration.

Uvicorn access logs are discarded.
The request middleware provides content-free request metadata instead.
Configured server, root and HTTP client logs use metadata formatting.

Production runtime startup has not yet been implemented.
A live Uvicorn integration test using fictional runtime assets verifies
health, request tracing, controlled error output and exclusion of sensitive
sentinels from captured stdout/stderr. This is not real-model integration.
New libraries that install their own handlers require review and tests.
Direct print calls, stderr writes and Python warnings are separate paths
and are not sanitized by this logging configuration.

## Tracing

Accept the Backend attempt GUID and generate one when the header is absent.
Echo it in X-Request-Id and use it in controlled error traceId.
The production resolver's invalid-header behavior remains TBD.
Current tests use an explicit valid/absent-header resolver.

## Remaining work

The logging and observability baseline is implemented.

- Complete DS-T-002 or obtain an explicitly approved written exception
  before closing DS-T-003.
- Perform production monitoring verification under DS-T-019.
- Verify production dependency logging under DS-T-019.

The Backend v1 decision confirms that BD-30 health monitoring
is sufficient for monitoring and logging only.
A degraded status does not block scan acceptance.

No alert thresholds are required from rasid-ai in v1.
No new monitoring stack or API contract change is introduced.

This decision does not approve X-12 or settle monitoring
requirements beyond v1.

## Proposed aggregate counters

Request counters are process-local and thread-safe.
Only established endpoint labels are retained.
The snapshot contains request_count and latency_ms_total per endpoint.
No request IDs, content, individual results or latency samples are retained.
Unknown paths are excluded. Snapshots are independent copies.
Counters reset on restart and do not provide p50/p95 or persistent metrics.
These remain an implementation baseline within the proposed [PD] scope.
No metrics endpoint or monitoring service has been added.

## PR #59 review corrections

The application factory now installs request tracing by default.
A supplied valid GUID is normalized to its UUID string representation.
An absent header generates a new GUID.
Invalid or repeated X-Request-Id headers return the established
400 validation_error envelope with a generated correlation ID.
Unexpected resolver failures return a safe internal_error response.

Request context supplies typed correlation metadata to inner log records.
Unexpected exceptions carry typed correlation and an established error code
so the configured server formatter can correlate its later error record.
Raw exception text is still excluded.

Framework request validation returns 400 validation_error without raw input.
Known framework HTTP errors map to existing codes with fixed messages.
Unclassified framework 422 errors become internal_error rather than guessing
whether the failure concerns an image or PII. The two established 422
responses continue to use explicit ServiceError codes.
Other framework statuses retain generic HTTP phrases without custom details.

The current and bilingual draft contracts describe the header behavior
and health error responses. No new error code or route is introduced.
Earlier invalid-header TBD and optional-tracing descriptions are superseded.
Pending B1, bilingual activation, model and infrastructure decisions remain pending.

## 2026-12-25 Runtime observability integration

Both supported offline runtime modes now initialize independent
RequestCounters instances and connect them to request middleware.

The counters are accessible internally through app.state.
No public metrics endpoint or monitoring service is introduced.

Focused verification passed 12 test methods:

- Five runtime counter and multilingual privacy tests.
- Seven existing request and service observability tests.

Arabic, English and mixed-language synthetic requests were tested
in both runtime modes. Request content and the synthetic service
key were excluded from captured request logs.

Successful and rejected requests are counted for established routes.
Unknown paths are excluded from aggregate counters.

The counters remain process-local and reset on restart.

Production dependency logging, agent/provider observability,
patternsVersion integration and pending alert decisions remain
outstanding. This evidence does not establish production readiness.

## Shared PII initialization and version metadata

The offline runtime now initializes the shared DE PII reference
implementation when RASID_PII_PATTERNS_PATH is configured.

The expected patterns version is pinned to 1.1.0.
The actual validated version is logged only after successful loading.
Missing libraries, invalid files and version drift reject initialization.

Initialization failures emit the established pii_scrub_failed code.
File contents, regex definitions, paths and raw exceptions are excluded.

An unconfigured offline runtime remains available for integration testing.
This does not authorize external processing without a scrubber.

The DE test mount is read-only and does not establish the production
deployment layout under TD-AI-02.

The earlier invalid-header TBD is superseded by PR #59.
The offline runtime entrypoint is implemented.
Production dependency integration remains outstanding.

## Component operational counters

Each offline runtime application owns an independent,
thread-safe ComponentCounters instance.

A request-scoped ContextVar binds the counters to the execution
context and restores the previous context on exit.

Agent aggregates use only the four established agent names:

- messageAnalyzer
- linkChecker
- factResearcher
- verdictWriter

Recorded values:

- Succeeded count.
- Failed count.
- Skipped count.
- Total elapsed latency in milliseconds.

Fatal errors and cancellation are recorded as internal failures
for the affected stage without changing exception propagation.
Stages not reached after a fatal failure are not counted as skipped.

Provider adapter aggregates contain:

- Attempts.
- Succeeded attempts.
- Failed attempts.
- Total elapsed latency in milliseconds.

Provider instrumentation starts after PII scrubbing, token
estimation, deadline validation and token reservation.

Retries are counted separately.
Pre-call privacy and budget failures do not increment attempts.

These counters measure adapter-level attempts, not independently
verified external network requests.

Offline integration adapters do not invoke external providers.

Counters retain no request content, identifiers, URLs, credentials,
provider replies or individual latency samples.

Counters are process-local and reset on application restart.
No persistent metrics storage, public metrics endpoint or new
monitoring infrastructure is introduced.

Production monitoring verification and production dependency
logging are deferred to DS-T-019 by the Backend v1 agreement.
No rasid-ai alert thresholds are required in v1.
Monitoring decisions beyond v1 remain open.

## Historical v1 baseline verification — 2026-12-26

The implemented logging, request correlation and operational
counter baseline was reverified in Linux Docker.

The full DS regression passed 1110/1110 test methods.

The shared PII version at that verification was 1.1.0.
The 1.2.0 upgrade was subsequently merged under BD-95.

Production monitoring verification and production
dependency logging remain assigned to DS-T-019.

The written DS-T-003 closure exception is recorded in
../closure-reports/DS-T-003_FINAL_CLOSURE_REPORT.md for reviewer confirmation.

Earlier implementation checkpoints are historical evidence.
The final closure report records the current acceptance status.

No production readiness or universal logging privacy
guarantee is claimed.


## Updated v1 baseline verification — 2026-12-27

The DS-T-003 logging and observability baseline was
reverified through official Data Science CI.

- Verified commit: `fd1ef1d359a1628d036ba0f57f6c427b198d4b8a`.
- CI run: https://github.com/Ali-Ahmed-Farag/Rasid/actions/runs/52159709991
- Targeted logging and observability tests: 16/16 passed.
- Regression: 1148 passed, 13 skipped, 0 failed.
- Shared PII version: 1.2.0.
- Shared PII contract cases: 68/68 passed.

The skipped tests require ONNX dependencies and are
not DS-T-003 logging or observability tests.

DS-T-002 is formally complete through PR #164, with
its task register corrected through PR #180.

The previously recorded dependency exception is no
longer required.

The OQ-33 / BD-30 v1 monitoring agreement remains
unchanged.

Production monitoring verification and production
dependency logging remain deferred to DS-T-019.

Backend approved the manual CI evidence and formal
DS-T-003 closure on 2026-12-27.

Closure becomes effective upon the authorized merge
of PR #165 using a merge commit.

No production readiness or universal logging privacy
guarantee is claimed.


## Backend closure approval — 2026-12-27

Backend (Mohamed) approved manual CI run 52159709991
on commit fd1ef1d359a1628d036ba0f57f6c427b198d4b8a.

The thirteen skipped ONNX-dependent tests remain a
documented test coverage limitation.

The ONNX graph security and vector validation tests
must be executed with the required dependencies
before any production approval.

Production monitoring verification and production
dependency logging remain deferred to DS-T-019.

H-01, X-12 and production readiness are not included
in this approval.
