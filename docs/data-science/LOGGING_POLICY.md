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

Runtime startup has not yet been implemented. Subprocess tests validate
the configuration; they do not establish behavior of a live Uvicorn process.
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
- Test live server output and unexpected failures.
- Add aggregate operational counters within the proposed metrics scope.
- Record patternsVersion at startup after the PII contract is available.
- Preserve pending alert decisions under OQ-33.
