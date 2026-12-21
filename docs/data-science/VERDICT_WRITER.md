# Verdict Writer

Task: DS-T-012.
Status: In progress.
Scope: offline output, evidence and policy validation checkpoint.

## Internal modules

| Module | Responsibility |
|---|---|
| verdict_output.py | Parse proposed writer fields and evidence references |
| writer_evidence.py | Prepare detached snapshots and resolve bound citations |
| verdict_policy.py | Assess explicit reason-support and sufficiency policies |
| writer_assembly.py | Assemble allowed drafts through the existing contract |

Internal evidence indices and reason/source attribution are not public API
fields. Sources come from supplied research evidence, never model descriptions.
A bounded confidence value is not a calibrated probability.
No production confidence or evidence threshold is selected.


## 2026-12-20 DS-T-012 output and citation validation

### Implemented

- Strict internal writer JSON rejects duplicate keys, unsupported fields,
  invalid enums, nonfinite/boolean confidence and unknown evidence positions.
- category=null is accepted only with verdict=Unsure.
- Summary/reason code-point limits and display-format checks are enforced.
- Models cannot submit sources through this internal output format.
- Writer evidence snapshots detach source descriptors and scrub evidence text.
- Prompt views contain only evidence positions and scrubbed text.
- Bound drafts cannot resolve citations against a different snapshot.
- Per-reason citations resolve only to sources belonging to referenced evidence.
- Explicit local callbacks assess reason support and evidence sufficiency.
- No callback can authorize a non-Unsure verdict without evidence and reasons.
- Rejected non-Unsure proposals raise internal EvidenceInsufficient.
- No replacement confidence, wording or public error code is invented.
- Approved writer fields use the existing response assembler and contract.

### Verified evidence

The locked Codespaces Docker runner passed all 516 tests in 15.386 seconds.
There were no failures, errors or skips.
All three offline failure-detection checks passed.
This checkpoint adds 29 methods to the preceding 487-test suite.
Base revision: 7fa4419adfa67fdf3cf285d061c4261781c5bf2d.
Documentation was added after the successful implementation run.

### Remaining acceptance

No writer provider call, prompt or automatic abstention flow exists yet.
Support/sufficiency callbacks are fictional test policies, not semantic proof.
Summary support, Egyptian Arabic quality, output PII safety and confidence
calibration are not established by structural validation.
Numeric references require the caller to use the same ordered prompt snapshot.
The snapshot is an internal trusted-code boundary, not an adversarial sandbox.

An explicit Unsure result passes the existing AI success schema.
Actual HTTP and Backend Completed integration are not proven here.
General writer failure behavior remains OQ-19.
Do not treat EvidenceInsufficient as a new public service error.
No shared schema or public response fields were changed.
DS-T-012 remains In progress.

## 2026-12-21 DS-T-012 offline writer integration

### Implemented scope

- Registered verdict-writer-v1 draft prompt with SHA-256 verification.
- Verified prompt version and file-path binding.
- Separated trusted instructions from untrusted input and evidence.
- Integrated verdict generation with the existing LLM adapter.
- Reused the existing PII gate and local link-redaction mechanism.
- Scrubbed input and evidence before token counting and provider calls.
- Excluded source metadata from the model prompt.
- Rejected generated summaries and reasons requiring PII redaction.
- Preserved fail-closed behavior when the scrubber fails.
- Bound generated evidence references to the original ordered snapshot.
- Integrated explicit reason-support and evidence-sufficiency callbacks.
- Assembled accepted verdicts through the existing response contract.
- Accepted explicit Unsure results with a null category.
- Rejected unsupported non-Unsure verdicts.
- Preserved provider errors instead of fabricating Unsure responses.
- Reused shared token accounting and bounded retry behavior.
- Enforced deadline checks across generation and final assembly.

### Internal modules

| Module | Responsibility |
|---|---|
| writer_prompt.py | Verified prompt loading, rendering and client wrapper |
| writer_privacy.py | Writer input and output privacy checks |
| verdict_writer.py | Gated generation and policy-controlled response assembly |

### Verified evidence

Base revision: 58f081555906d5b701ae65a138db68afbaa51705.

The locked Codespaces Docker CI runner completed successfully.

| Verification | Result |
|---|---|
| Python runtime | 3.11.18 |
| Dependency consistency | PASS |
| Previous regression suite | 516/516 |
| New verdict writer tests | 26/26 |
| New writer prompt tests | 11/11 |
| Full regression suite | 553/553 |
| Offline failure-detection checks | 3/3 |
| Shared PII v1.0.0 cases | 40/40 |

This checkpoint adds 37 test methods to the preceding 516-test suite.

Test image:
sha256:f56c7136a05c9ca846e8e53322d4ca6ddd7ec856f6fa67c0ca8b6964af30f6f5

The existing Starlette deprecation warning does not fail the suite.
No dependency changes were introduced to address that warning.

### Remaining acceptance and limitations

This checkpoint supersedes earlier statements that no writer prompt
or provider-call integration exists. Both now exist as offline components.

- Provider execution is verified using fictional offline test clients.
- No production LLM provider or model has been selected.
- Prompt separation does not establish resistance to all prompt injections.
- Privacy checks do not establish complete PII detection.
- Shared PII verification covers v1.0.0, not v1.1.0.
- Shared PII case parity does not establish production H-01 enforcement.
- Support and sufficiency callbacks remain trusted injected policies.
- Production semantic support and summary verification remain outstanding.
- Egyptian Arabic output quality requires evaluation.
- Confidence calibration and production thresholds remain unresolved.
- Explicit Unsure is supported; automatic abstention is not implemented.
- Synchronous callbacks cannot be interrupted by deadline checks.
- Late successful results are rejected after deadline expiration.
- Full orchestrator, HTTP and Backend Completed integration remain pending.
- General writer failure behavior remains subject to OQ-19.

No public API fields, shared schemas or public error codes were changed.
EvidenceInsufficient remains an internal exception.

DS-T-012 remains In progress.
This checkpoint is not production activation or full task acceptance.
