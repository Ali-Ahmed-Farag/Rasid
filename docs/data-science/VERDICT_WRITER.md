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
