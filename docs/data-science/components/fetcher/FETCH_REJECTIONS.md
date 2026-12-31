# Fetch rejection classification

## Internal categories

All rejection classes preserve FetchPolicyError compatibility.

| Exception | rejection_kind | Meaning |
|---|---|---|
| FetchDestinationBlocked | destination | Forbidden address, hostname or port, or an unverified connected peer |
| FetchURLRejected | url | Unsupported initial URL form |
| FetchResponseRejected | response | Rejected response format, content, size, headers or redirect response |
| FetchPolicyError | policy | Other policy or configuration rejection |
| FetchTransportError | null | Connection or transport failure |
| FetchTimeoutError | null | Fetch timeout |

An unsupported URL form supplied by a redirect is classified as a rejected
response. A redirect to a forbidden destination remains a destination block.
Malformed protocol data and truncated responses are response rejections.

The fixed legacy message text remains unchanged. Determine the category
from the exception type and rejection_kind, not from that text.

## Agent behavior

unsafe_blocked records destination blocks only.
Response, URL and generic policy rejection cannot set that flag.

The caller-supplied unsafe_link_status retains its existing explicit
destination-block behavior. It applies to the summary only when all
recorded failures are destination blocks.
Other rejection categories produce Failed while retaining valid evidence.

An existing destination block is not erased if a later link has a different
failure. Every failure retains its position, stage and category internally.
These fields are not public response fields.

Per-link continuation, bounded selection, total deadline, cancellation,
privacy failure and rate-limit propagation retain their existing controls.
No failed or rejected fetch is retried by this change.

## Verification

The locked Codespaces Linux runner passed 398 tests without failures or skips.
Ten new methods cover classification and cross-layer propagation.
The existing three failure-detection checks and pip check passed.

```bash
bash ai/scripts/run_ci_tests.sh
```

Tests use in-memory streams and offline connection/resolver substitutes.
No new address, port, content type or response-size allowance is introduced.

## Remaining acceptance

A destination-policy block is not evidence that a URL is malicious.
The final destination-block label still needs its existing shared decision.

Real feed integration, source provenance, minimum-indicator privacy policy,
deployment egress evidence and operational measurements remain outstanding.
The task-specific acceptance criteria remain authoritative.
DS-T-005 and DS-T-010 remain In progress.
