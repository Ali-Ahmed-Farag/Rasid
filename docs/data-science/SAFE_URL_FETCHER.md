# Safe URL Fetcher

Task: DS-T-005. Implementation remains in progress.

## Entry point

`rasid_ai.safe_fetcher.fetch_url(value, policy=FetchPolicy(...))`

Every policy value is explicit. No production port, media-type, timeout or
size defaults are selected by this implementation.

The result contains status, headers and bounded body bytes. Its repr hides
content. Returned bytes are untrusted and require H-01 scrubbing before
external AI processing. No production analysis route is wired yet.

## Implemented controls

- HTTP and HTTPS only; reject URL credentials, localhost, scoped addresses,
  control characters, whitespace and backslashes.
- Explicit allowed ports.
- Validate every IPv4/IPv6 resolver answer; reject the entire answer set
  if any address is nonpublic.
- Conservatively reject IPv6 transition mechanisms.
- Connect numerically to the first approved IP without a second hostname
  lookup. No connection retry is implemented.
- Verify the peer before TLS and after stream creation.
- Use the original hostname for Host and verified TLS SNI.
- No environment proxy handling, cookies or caller-supplied credentials.
- Follow redirects manually, revalidating each destination and DNS result.
  At most three redirects are followed.
- Require one valid Location header for followed redirects.
- Explicit DNS, connection, exchange and total time limits.
- Count actual response header wire bytes, including informational responses.
- Enforce declared and streamed body limits.
- Require an allowed Content-Type; reject compressed content and trailers.
- Close connections on completion, failure and cancellation.
- Return generic FetchPolicyError messages without destination details.
- The fetch modules do not emit operational logs.

## Verification evidence

Windows/Python 3.11.8: 146 tests discovered, 145 passed and one POSIX-only
live-server test skipped. pip check passed.

Independent final archive verification on Linux/Python 3.12.16: all 146
tests passed without skips, including the live-server test. Dependencies
were installed from requirements-test.lock.txt and pip check passed.

The fetcher tests use offline fixtures and dependency substitutes. The
existing live-server logging test uses loopback HTTP. These results do not
establish production network isolation, live destination behavior or
target-environment performance.

## Remaining delivery work and limitations

- Review additional URL/parser boundaries and transport integration evidence.
- Confirm approved operational ports, media types and numeric limits.
- Measure latency and resource use on the target environment.
- Header bytes are currently read one at a time; performance is unmeasured.
- System DNS resolution uses the event-loop executor. A timeout stops waiting
  but cannot terminate the underlying resolver thread. Concurrency/resource
  behavior requires review before production activation.
- Backend 2/Infrastructure owns Compose/VPS outbound restrictions and their
  deployment evidence.
- Preserve TD-SP-02 acceptance and network-policy decision status.
- Preserve provisional B1 decisions pending X-12.
