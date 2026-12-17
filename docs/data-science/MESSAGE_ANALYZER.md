# Message Analyzer

Task: DS-T-009. Status: In progress.

## Implemented scope

- Extract phones locally through an injected DE-owned rule implementation
  before scrubbing. Missing/failed extraction fails closed.
- Scrub input before prompt rendering, token counting or provider access.
- Check all locally extracted phone literals against scrubbed input before
  limiting the returned phone list to five.
- Keep locally extracted phones out of provider input and token counting.
- Render the draft prompt and untrusted text in separate JSON keys.
- Count the same rendered prompt that the wrapped client sends.
- Require JSON output containing only claims, links and entities.
- Reject duplicate JSON keys, nonstandard constants, unsupported output fields,
  invalid list types and list-limit violations.
- Require extracted strings to occur literally in the scrubbed input.
- Normalize/deduplicate links in source appearance order.
- Return an internal Succeeded/Failed result, not a new public API envelope.
- Isolate ordinary provider/output failures as agent Failed.
- Propagate pii_scrub_failed, cancellation and pending budget exhaustion.
- Retain no request state beyond the call and emit no content logs.
- Include prompt assets in Dockerfile.test.

## Evidence

Final Windows/Python 3.11.8: 281 tests discovered, 280 passed and one
POSIX-only live-server test skipped. pip check passed.

Independent earlier review archive on Linux/Python 3.12.16: all 278 tests
passed using requirements-test.lock.txt. pip check passed.

Review then replaced substring-only link membership with conservative
complete URL-token matching. Three regression tests were added.
The final Windows run includes that correction; no Linux rerun is claimed.

Dockerfile.test now copies prompt assets. Rebuilding/running the updated
container remains unverified.

## Remaining work and limitations

- Actual DE phone extraction/scrub rules and parity are unavailable.
- Fake test callbacks do not establish real PII removal.
- Literal phone checks do not establish normalized-variant detection.
- Exact substring checks are conservative and may reject valid paraphrases;
  they do not establish semantic claim grounding.
- Links must exactly match conservative URL tokens found in scrubbed input.
  Attached punctuation/quotation ambiguity may reject valid links and requires
  evaluation. This is not semantic grounding. H-05 remains mandatory.
- Prompt message-analyzer-v1 is a draft for testing under PD-05.
- JSON key separation is not a proven prompt-injection defense.
- Real provider role separation, Arabic/Egyptian extraction quality and
  adversarial/prompt evaluations remain pending.
- Production orchestrator/routes, real provider and real rules are not wired.
- No final verdict, sources or fetched-page analysis is produced by this agent.
- B1 decisions remain provisional pending X-12.
