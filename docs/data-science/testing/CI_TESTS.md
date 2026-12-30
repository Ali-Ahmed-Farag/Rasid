# Data Science CI

## Run

From the repository root on a Linux host with Bash and Docker:

```bash
bash ai/scripts/run_ci_tests.sh
```

The script builds ai/Dockerfile.test with the pinned dependency lock,
prints the image identity and Python version, runs pip check, executes
the full unittest suite, verifies three offline failure-detection cases,
and checks shared DE PII cases through the DS PII Gate.
A failed command causes a nonzero exit.

The runner uses the built image identifier for subsequent commands.
Tests run with external networking disabled and loopback available.
The build needs access to the base image and dependency packages unless
the required layers are already cached.

## Dedicated Data Science CI

- Workflow: .github/workflows/ds-ci.yml
- Job: ds-build-test
- Runner: ubuntu-latest
- Timeout: 20 minutes
- Implementation PR: #97

The workflow runs on pull requests to main, pushes to main,
and manual dispatch.

Unrelated pull requests skip expensive tests.
Push and manual events run the full checks.

Relevant paths:

- ai/
- docs/data-science/
- data-engineering/contracts/pii/
- data-engineering/pii/
- data-engineering/pii-cases
- .github/workflows/ds-ci.yml

No branch protection or required-check settings were changed.

## Failure-detection evidence

The existing tests are exercised with deliberately invalid in-memory
test doubles for three selected behaviors:

- Missing scrubber incorrectly permits continued processing.
- A nonpublic answer is incorrectly accepted by address validation.
- An invalid response incorrectly bypasses schema rejection.

Each baseline must pass. The invalid replacement must cause exactly one
assertion failure with no errors or skips. The restored baseline must pass.
Temporary patches are removed before continuing. Repository files are
not altered by the failure-detection checks.

This evidence covers selected regression assertions. It does not establish
PII detection quality, shared-rule parity or operational egress controls.

## Shared PII integration

The verifier is ai/scripts/verify_shared_pii.py.

DE artifacts are mounted read-only into the offline test container.
The actual DE reference implementation runs through the DS PII Gate.
Contract version and case count are read dynamically.

Output mismatches and integration errors cause a nonzero exit.
Mismatch reports do not print raw input or expected/actual text.

## Acceptance and outstanding work

Hosted Data Science CI execution is verified through PR #97.

DS-T-020 remains In progress pending full acceptance review.
DS must maintain tests as remaining capabilities are implemented.

Shared PII compatibility does not establish comprehensive detection
quality, .NET parity or production H-01 enforcement.

Later OCR, evaluation and runtime integration coverage remain outstanding.

No provider credentials or real user content are required during tests.
No CODEOWNERS or branch protection settings were changed.
This contribution does not configure ds-build-test as a required check.

## Verification evidence - 2026-12-21

- Local DS unittest suite: 516/516 passed.
- Python runtime: 3.11.18.
- Dependency consistency: passed.
- Offline failure-detection checks: 3/3 passed.
- Shared PII v1.0.0: 40/40 passed.
- Workflow YAML validation: passed.
- Initial path-filter scenarios: 14/14 passed before Git-native refinement.
- Intentional PII output mismatch: correctly rejected.
- PR #97: all four checks passed.
- DS pull request CI: passed in 34 seconds.
- DS main push CI: passed in 51 seconds.

Implementation commit: a4869a5295c244955eff9cb1934137523fabbfa6.
Merge commit: 8a529baa23c7c6be12b7ccfc21879c34108e220d.
PR workflow run: 50892747574.
Main workflow run: 50893315343.
