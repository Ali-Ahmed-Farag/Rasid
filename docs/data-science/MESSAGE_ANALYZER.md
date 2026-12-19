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
- Draft v2 instructs the model to return an empty links list.
  The analyzer fills result links from local extraction.
- Reject duplicate JSON keys, nonstandard constants, unsupported output fields,
  invalid list types and list-limit violations.
- Require model-extracted claims and entities to occur literally in the provider-visible scrubbed text.
- Extract HTTP(S) links locally from the original message and normalize/deduplicate them in appearance order.
- Remove every recognized URL token after scrubbing and before token counting or provider access, including tokens beyond the five-link output limit.
- Populate result links from local extraction and retain them on ordinary agent failure.
- Return an internal Succeeded/Failed result, not a new public API envelope.
- Isolate ordinary provider failures as agent Failed.
- Propagate InvalidModelOutput as the established internal_error.
- Preserve rate_limited and its validated Retry-After guidance.
- Propagate pii_scrub_failed, cancellation and pending budget exhaustion.
- Retain no request state beyond the call and emit no content logs.
- Include prompt assets in Dockerfile.test.

## Historical initial-implementation evidence

Final Windows/Python 3.11.8: 281 tests discovered, 280 passed and one
POSIX-only live-server test skipped. pip check passed.

Independent earlier review archive on Linux/Python 3.12.16: all 278 tests
passed using requirements-test.lock.txt. pip check passed.

Review then replaced substring-only link membership with conservative
complete URL-token matching. Three regression tests were added.
The final Windows run includes that correction; no Linux rerun is claimed.

This initial checkpoint did not verify rebuilding the prompt-bearing
container. Subsequent locked-container runs, including the dated
correction below, supersede that limitation.

## Remaining work and limitations

- Actual DE phone extraction/scrub rules and parity are unavailable.
- Fake test callbacks do not establish real PII removal.
- Literal phone checks do not establish normalized-variant detection.
- Exact substring checks are conservative and may reject valid paraphrases;
  they do not establish semantic claim grounding.
- Local links use conservative HTTP(S) tokens from the original message.
  Attached punctuation/quotation ambiguity still requires evaluation.
  Bare domains, obfuscated links and general PII detection are outside
  this lexical correction. H-05 remains mandatory before fetching.
- The loader selects draft message-analyzer-v2 under PD-05.
- Historical v1 is retained for earlier checkpoint reproducibility.
- JSON key separation is not a proven prompt-injection defense.
- Real provider role separation, Arabic/Egyptian extraction quality and
  adversarial/prompt evaluations remain pending.
- Production orchestrator/routes, real provider and real rules are not wired.
- No final verdict, sources or fetched-page analysis is produced by this agent.
- B1 decisions remain provisional pending X-12.

## 2026-12-19 DS-T-009 local-link privacy correction

### Change and observed behavior

The analyzer collects up to five unique normalized HTTP(S) links from
the original message without network access.
Paths and queries remain available in the internal result.
Credentials and fragments are removed by existing normalization.

After the supplied scrubber succeeds and the local phone-literal checks
pass, every recognized URL token is removed from the provider-visible
text. Removal covers links beyond the output limit.
The counter receives the same rendered prompt sent to the wrapped client.
Retry attempts repeat this separation.

The model output retains its existing claims/links/entities JSON shape.
Because the provider-visible text has no recognized URL tokens, nonempty
model-generated links fail source-membership validation.
Result links come from local extraction, including on ordinary
provider/output failure.

### Verified Linux evidence

The tested implementation working tree is based on
8a30c0093bb61ec8fff39edfe46a1e7722de0d3c.

Command bash ai/scripts/run_ci_tests.sh completed in Codespaces.
Container Python was 3.11.18.
The full suite passed 344 tests in 7.363 seconds, with zero failures,
errors or skips. This includes 15 new local-link/privacy methods.

Tests inspect the actual client and token-counter arguments, retained
local links, URL removal beyond five links, retries, model link rejection
and zero counter/provider calls when scrubbing fails.

All three existing failure-detection checks passed.
pip check and git diff --check passed.
Tests ran with external networking disabled and loopback available.

The image identifier printed by the runner was
sha256:4612982030210b637b062f1f1ed3c00079d83a815eac77732105db4fcdb272bd.

Documentation changes were made after the successful implementation run.
Earlier test totals above remain historical evidence.

### Remaining acceptance

DS-T-009 remains In progress.
This correction uses the existing conservative HTTP(S) token rule.
It does not establish complete URL detection, real PII removal,
normalization parity or semantic claim grounding.

DE-owned phone/scrub rules and shared cases remain required.
Service-error propagation, production wiring and provider/prompt
evaluation remain outstanding DS work or dependencies.

Local links must pass H-05 before fetching. Downstream components must
preserve the separation between local URL data and external model text.
No prompt version, public API field or OpenAPI document changes here.
The existing prompt remains a draft.

Complete requires the original DS-T-009 acceptance criteria and evidence,
including its applicable cleaning, failure and integration requirements.
DS-T-011 remains Not started.

## 2026-12-19 shared service-error update

See AGENT_ERROR_HANDLING.md and the dated progress record for the
357-test locked Linux run and current error classification.
This update supersedes earlier isolation of malformed model output.
Ordinary optional failures retain their existing isolation behavior.
The task remains In progress.

## 2026-12-19 message prompt v2 local-link alignment

The loader selects draft message-analyzer-v2 for offline testing.
The existing claims/links/entities output shape is preserved.
The model must return an empty links list while local code owns link extraction.
Historical v1.txt is unchanged and remains in the registry.
The current loader rejects loading v1.txt as its selected prompt.

Canonical text hashes use strict UTF-8 and the existing LF normalization.

| Version | Canonical SHA-256 |
|---|---|
| message-analyzer-v1 | 32193997b3506ca818b6e6cc3453d3cf5da755fcbe0e3ef2eabfc4e976fa9bfd |
| message-analyzer-v2 | 04a0a1a5d68d58b50613af9f4e1018885be0a27c16be003203eac5e917df6f90 |

The tested implementation working tree is based on
e8776fd63444a31957262478af16ca8cc680ef02.

Command bash ai/scripts/run_ci_tests.sh passed in Codespaces.
All 388 locked Linux tests passed in 9.040 seconds without failures,
errors or skips. Three new methods verify both version hashes,
historical-file rejection and actual loaded-v2 client/counter inputs.

The same rendered prompt reached the client and counter.
The result retained the locally extracted fictional link.
URL path/query sentinels were absent from provider input.

The three existing failure-detection checks passed.
pip check, git diff --check and the unchanged-v1 diff check passed.
Test containers used external networking disabled with loopback available.
Documentation was updated after the successful implementation run.

DS-T-009 and DS-T-023 remain In progress.
Draft loader selection is not production approval or measured model quality.
Real DE rules and parity, provider integration, Arabic/Egyptian quality,
adversarial evaluation and production wiring remain outstanding.
DS-T-023 also requires release-component linkage and report integration.
PD-05 and existing pending decision statuses are preserved.

No public extraction shape or OpenAPI change is introduced.
DS-T-011 remains Not started.
Implementation is recorded under
`fix(ds): align draft message prompt with local link extraction`.
Resolve its resulting hash from Git history.
