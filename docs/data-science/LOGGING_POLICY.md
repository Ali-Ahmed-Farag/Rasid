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

- Configure the production runtime entrypoint.
- Retest logging with the eventual production bootstrap and real dependencies.
- Extend proposed aggregate counters when agent/provider components exist.
- Record patternsVersion at startup after the PII contract is available.
- Preserve pending alert decisions under OQ-33.

## Proposed aggregate counters

Request counters are process-local and thread-safe.
Only established endpoint labels are retained.
The snapshot contains request_count and latency_ms_total per endpoint.
No request IDs, content, individual results or latency samples are retained.
Unknown paths are excluded. Snapshots are independent copies.
Counters reset on restart and do not provide p50/p95 or persistent metrics.
These remain an implementation baseline within the proposed [PD] scope.
No metrics endpoint or monitoring service has been added.
