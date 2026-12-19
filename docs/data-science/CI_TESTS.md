# AI CI test contribution

## Run

From the repository root on a Linux host with Bash and Docker:

```bash
bash ai/scripts/run_ci_tests.sh
```

The script builds ai/Dockerfile.test with the pinned dependency lock,
prints the image identity and Python version, runs pip check, executes
the full unittest suite and verifies three offline failure-detection cases.
A failed command causes a nonzero exit.

The runner uses the built image identifier for subsequent commands.
Tests run with external networking disabled and loopback available.
The build needs access to the base image and dependency packages unless
the required layers are already cached.

## Backend 2 integration

Backend 2 owns the root workflow. Add a job under its existing jobs mapping,
following the repository's workflow review process.

```yaml
  ai-tests:
    name: ai-tests
    runs-on: ubuntu-latest
    timeout-minutes: 20
    permissions:
      contents: read
    steps:
      - uses: actions/checkout@v7
      - name: Run locked AI tests
        run: bash ai/scripts/run_ci_tests.sh
```

The shared workflow already targets pull requests to main and pushes to
main without a paths filter. Preserve its existing triggers and jobs.

This contribution does not change branch protection or required checks.
The job name is a proposed integration name for Backend 2 review.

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

## Acceptance and outstanding work

DS-T-020 is In progress until the command runs in hosted CI and the
original task acceptance criteria have evidence.

Backend 2 must integrate the command and provide the hosted run result.
DS must maintain tests as the remaining service capabilities are implemented.

Current missing capabilities and external decisions remain recorded under
their owning tasks. Shared PII cases and .NET parity require the DE and
Backend artifacts. Later OCR, evaluation and integration coverage must be
added when those implementations exist.

The supplied scripts require no provider credentials, real user content
or external target access during tests.
