# Model Quality Report Contract

## Status

- Task: DS-T-017
- Contract status: Draft, pending H-07 approval.
- Report schema version: 1
- JSON Schema dialect: Draft 2020-12

## Artifacts

- `model-quality-report.schema.json`
- `examples/model-quality-open.example.json`
- `examples/model-quality-egy.example.json`

Both examples contain synthetic metrics for contract testing only.
They must not be published as actual model evaluation results.

## Report Structure

One report is produced per test set.

Supported test set names are `open` and `egy`.

Report identity is based on the combination of
`modelVersion` and `testSetVersion`.

Category metrics and Unsure metrics are required.
Verdict metrics are optional and require independent risk labels.
Calibration metrics are optional.

Unsure represents abstention, not a ground-truth risk class.

No active inference API contract is changed by this draft.

## Validation Rules

- Required fields must be present.
- Unexpected fields are rejected.
- datasetVersion must contain 1-64 ASCII characters.
- Allowed characters: A-Z, a-z, 0-9, dot, underscore and hyphen.
- Required pattern: `^[A-Za-z0-9._-]{1,64}$`.
- Whitespace and trailing newlines are rejected.
- Other version field constraints remain unchanged.
- Classification ratios must be between zero and one.
- Support and confusion matrix counts must be non-negative integers.
- Each classification label must occur exactly once in perClass.
- Confusion matrices use three rows and three columns.
- Category matrix order: Scam, Misinformation, Normal.
- Verdict matrix order: Safe, Suspicious, Dangerous.
- Evaluation timestamps use UTC with a Z suffix.

The strict field rules, matrix ordering and timestamp representation
are proposed draft constraints subject to team review.

JSON Schema validation does not establish mathematical consistency,
dataset integrity, independent risk labels or actual model quality.

Semantic metric validation and abstention denominator rules remain
part of the evaluation implementation.

## Verification

The schema and both synthetic examples were validated inside
the locked AI test container without network access.

Regression results:

| Verification | Result |
|---|---|
| Main test suite | 891 passed |
| Model quality contract tests | 31 passed, included in main suite |
| OCR integration tests | 10 passed |
| Total automated tests | 901 passed |
| Shared PII integration | PASS |
| Full CI runner | PASS |

Run the complete verification from the repository root:

    bash ai/scripts/run_ci_tests.sh

## Remaining Work

- Backend contract review and H-07 approval.
- Semantic metric consistency checks.
- Dataset and test set version verification.
- Arabic, English and mixed-language evaluation.
- Leakage prevention and reproducibility checks.
- Real evaluation reports using approved test sets.

No production quality thresholds or measured model scores
are established by this draft.
