# Fact Researcher

Task: DS-T-011.
Stage: partial offline implementation; full task acceptance pending.

## Scope

Research individual claims rather than forwarding a complete message.
Use fictional claims, explicit test doubles and offline tests initially.
Do not activate an external provider.

Reuse the existing scrub gate, prepared alias-bound Retriever,
request-local evidence batches and approved-source projection.
No LLM query rewriting or summarization is introduced in the initial scope.

## Proposed internal flow

1. Validate caller-supplied policy and establish one monotonic agent deadline.
2. Scrub claims before embedding or provider lookup.
3. Retrieve through the prepared read-only claims_current interface.
4. Keep evidence selections tied to the batch that produced them.
5. Require explicit provenance, license and display approval before citations.
6. Return internal agent state and traceable candidate evidence.
7. Leave final verdict, confidence and evidence sufficiency to their owners.

Search limits, score thresholds and time budgets must be explicit inputs.
No production ranking threshold or model choice is established here.
A query match or an approved citation does not prove that a claim is true.

## Error requirements

- Scrub failure propagates pii_scrub_failed before downstream access.
- Cancellation propagates and must stop subsequent work.
- Invalid model output and throttling retain established service behavior.
- Ordinary dependency failures are isolated within the agent.
- Agent deadline exhaustion stops subsequent work.
- Preserve previously collected valid evidence where the final policy allows it.
- Empty retrieval means no evidence, never a Safe verdict.
- Partial failure and final agent status require explicit regression coverage.
- Do not log claims, evidence text, private identifiers or exception content.

## Fact Check boundary

OQ-14 and X-02 remain unresolved.
Provider selection, wire schema, credentials, privacy terms and allocation
between agents are not decided by this component.

An offline provider stub will be introduced behind an internal interface.
Its fictional records will not define or impersonate a DE or provider schema.
External evidence must have a validated, traceable path before citation.
No raw provider dictionary may bypass source validation.

## Planned acceptance tests

- Only scrubbed claims reach embedding and provider substitutes.
- Missing or failing scrubbers prevent downstream calls.
- Citations originate from evidence returned for the same request.
- Unknown, cross-request and unapproved selections cannot become citations.
- Empty, rejected, duplicate and delayed evidence is handled explicitly.
- A failed dependency does not fabricate evidence or a safety verdict.
- Timeout and cancellation stop later operations.
- Results and representations expose no private test sentinels.
- Shared service errors preserve their established type and retry guidance.

## Outstanding integration

DE configuration, payload schema, approved data and model assets remain needed.
Real source approval and Python/.NET PII parity remain unverified.
Actual Fact Check integration awaits OQ-14 and provider privacy approval.
Orchestrator wiring and complete-scan behavior remain DS-T-013 work.

Verified checkpoint evidence and limitations are recorded below.
DS-T-011 remains In progress. No external provider is activated.

## 2026-12-20 DS-T-011 offline RAG checkpoint

### Implemented

- FactCheckClient internal interface and scripted offline stub.
- Raw replies have redacted representations and are not accepted as citations.
- Single-attempt lookup scrubs claims before client access.
- Lookup checks elapsed scrub time, timeout and caller-supplied response length.
- RAG claim processing reuses the existing scrubbed retrieval/source helpers.
- Multi-claim RAG processing isolates ordinary failures under one deadline.
- Cancellation, privacy failure, throttling and invalid model output propagate.
- Internal citations retain input positions and retained-source indices.
- Source deduplication preserves attribution; trimming is explicitly signalled.
- Empty evidence does not create a verdict or imply safety.

### Verified evidence

The locked Codespaces Docker runner passed all 438 tests in 11.354 seconds,
with no failures, errors or skips. Three offline failure-detection checks
passed. The checkpoint adds 34 test methods to the previous 404-test suite.
Tests use fictional records and explicit substitutes.
Documentation was updated after the successful implementation run.

### Explicit limitations

This is a partial RAG implementation, not the complete factResearcher.
The Fact Check lookup helper is not called by research_facts.
Provider reply decoding and trusted evidence conversion remain unimplemented.
No raw Fact Check reply can become a citation through this checkpoint.

The RAG selection callback receives an opaque retrieval batch.
Tests select known fictional positions. Actual content-based selection,
ranking and match verification need an explicit validated inspection
interface and evaluated policy; they are not implemented by fixed indices.

RagClaimResult and FactResearchResult expose approved source descriptors,
not a full evidence-text handoff for verdictWriter.
That handoff and semantic support evaluation remain outstanding.
Succeeded means this RAG execution finished, not that a claim is true,
evidence is sufficient or the full Fact Check branch completed.

Caller-supplied limits are not production defaults.
Response character limits are checked after client return; concrete transport
must bound reading before buffering. Cooperative async deadlines do not
preempt blocking synchronous callbacks.
One lookup attempt is implemented; no retry behavior is claimed.

Source approval callbacks and fake scrubbers do not prove real provenance,
licensing, PII removal or Python/.NET parity.
Provider choice, response schema and privacy terms remain OQ-14/X-02 work.
DE model/config/payload delivery and runtime integration remain outstanding.
No public response fields or shared DE schema were changed.
DS-T-011 remains In progress.

## 2026-12-20 DS-T-011 evidence inspection and handoff

### Implemented

- Trusted local selection code can inspect detached candidate text and
  batch-local indices, with immutable candidates and redacted representations.
- Inspection does not grant source approval or permit provider forwarding.
- Selected sources still require explicit provenance/license/display approval.
- Selected retained evidence text passes the supplied scrubber before handoff.
- Missing or failing evidence scrubbing propagates pii_scrub_failed.
- Internal agent results retain claim position, retrieval position, source
  position and scrubbed text.
- Global source deduplication remaps evidence positions.
- Evidence whose source is removed by the eight-source cap is omitted.
- Claim citations explicitly signal source trimming.
- No writer or external provider is called by the handoff.

### Verified evidence

Based on merged PR #81 at c2976c9bcf4412ceb36ee402faf53d8b11c02263,
the locked Codespaces Docker runner passed all 457 tests in 12.281 seconds.
There were no failures, errors or skips.
All three offline failure-detection checks passed.
This checkpoint adds 19 methods to the preceding 438-test suite.
Documentation was updated after the successful code run.

### Remaining scope

This checkpoint supersedes the earlier limitations stating that no candidate
inspection interface or evidence-text handoff exists. Both now exist.
Content-based selection is demonstrable through injected fictional policies;
a production ranking policy and semantic support evaluation are not supplied.

The writer must retain its provider privacy gate, prompt-injection handling,
token limits and timeout controls. Internal evidence is untrusted data.
A scrubber callback returning text does not prove real PII removal.

Raw Fact Check replies still have no trusted decoder or evidence conversion
and are not integrated into research_facts.
Provider selection/schema/privacy remain pending OQ-14/X-02.
DE rules, approved data, model assets, parity and runtime integration remain.
The public response contract and DE schema are unchanged.
DS-T-011 remains In progress.

## 2026-12-20 DS-T-011 optional Fact Check evidence integration

### Implemented scope

- An internal immutable candidate type carries evidence text, public source
  title/URL and adapter-supplied source/license metadata.
- This internal type defines no external provider or DE wire schema.
- A trusted injected decoder produces candidates, which are shape-checked.
- Explicit local selection and approval are required before source projection.
- Selected evidence is scrubbed before internal handoff.
- Raw replies never become citations directly.
- The agent can run an optional trusted Fact Check research callback after RAG.
- Ordinary branch failures preserve valid evidence and allow later work.
- Cancellation, pii_scrub_failed, rate_limited and invalid model output
  retain established propagation.
- One total agent deadline bounds both branches and all claims.
- Evidence records retain rag/fact_check origin.
- Citations merge per claim and remap to retained source positions.
- No retries, provider choice or network client are added.

### Verified evidence

Based on PR #82 merge 56b7c09db4e957b1b02821f38332ccb72f213a8a,
the locked Codespaces Docker runner passed all 479 tests in 13.709 seconds,
without failures, errors or skips.
All three offline failure-detection checks passed.
This checkpoint adds 22 methods to the previous 457-test suite.
Fictional adapters and policies are used. Documentation and agent docstrings
were updated after the successful implementation run.

### Current limitations and acceptance

This supersedes historical statements that no generic Fact Check decoder
boundary or agent integration exists. Those internal paths now exist.

A provider-specific transport and decoder still require OQ-14/X-02 decisions.
The optional callback is trusted local orchestration, not a raw provider
client; it must retain the scrub-gated lookup and evidence-validation path.
Callback metadata does not prove provenance, licensing or claim support.
Text scrubbing does not establish privacy of all source metadata.
Concrete transport must enforce reading limits before buffering.

No production ranking or semantic sufficiency policy is selected.
Real DE PII rules, config, model assets and approved data remain missing
from this implementation evidence; parity is not established by test doubles.
Writer/runtime integration and evaluated quality remain outstanding.
The service API and shared DE schemas are unchanged.

DS-T-011 remains In progress. This is an offline component checkpoint,
not production activation or full task acceptance.

## 2026-12-20 DS-T-011 explicit evidence ranking

### Implemented and verified

- rank_evidence_scores returns original candidate positions by descending score.
- Ties preserve input order and the explicit minimum score is inclusive.
- The caller must supply limit and minimum_score; no production defaults exist.
- Nonfinite scores, booleans and invalid policy values fail with fixed errors.
- Scores are not mutated, normalized or interpreted as confidence.
- Integration tests bind ranked positions to the same inspected RAG batch.
- A high score does not bypass source approval or evidence scrubbing.

The locked Codespaces Docker runner passed 487 tests in 13.760 seconds,
without failures, errors or skips. All three offline failure-detection checks
passed. Eight new methods supplement the preceding 479-test suite.
Documentation was updated after the successful implementation run.
Base revision: a14443a62fa1dc23dc4a2f5bce0e0824707010f3, PR #83 merge.

### Remaining acceptance

This is a reusable ranking mechanism, not a relevance or truth model.
It is available to injected selectors and is not automatically enabled.
Callers must compute local scores for the same candidate snapshot.
Production scoring, threshold calibration and semantic support evaluation
remain outstanding. No scoring provider or model was selected.

Concrete Fact Check transport/decoder and provenance/privacy approval,
DE artifacts, real PII rules/parity and runtime integration remain outstanding.
DS-T-011 remains In progress; this checkpoint does not establish full acceptance.
