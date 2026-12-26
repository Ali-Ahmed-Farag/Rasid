# DS-T-014 — Final Technical Acceptance Review

Owner: Amr Nabil — Data Science
Date: 2026-12-26
Service: rasid-ai
Source commit: 5e47b829beeba7e5699212fce4c1c34edf42c75d
Implementation and evaluation PR: #145 (merged)

Status: Technical verification completed.
Formal task closure remains pending.

## 1. Final Regression Verification

Steps 467 and 468 verified the current source in Linux Docker
with external network access disabled.

- Real local OCR integration: 10/10 passed.
- H-06 boundary tests: 18/18 passed.
- Image pipeline and validation: 40/40 passed.
- Short OCR behavior: 19/19 passed.
- OCR assets and resource tests: 35/35 passed.
- Full DS regression: 1110/1110 passed.
- Full regression duration: 54.659 seconds.
- Arabic and English asset checksums: verified.
- Repository unchanged during verification.
- Exit code: 0.

Focused test groups must not be added to the full regression
total. The real OCR integration suite was executed separately.

## 2. Image Processing and Privacy

The tested baseline includes:

- Static JPEG, PNG and WebP validation.
- Provisional 10 MiB upload limit.
- Provisional 4096-pixel longest-side limit.
- Provisional 16,000,000 decoded-pixel limit.
- Rejection of corrupted and animated images.
- Tested metadata removal.
- OCR process timeout and cancellation.
- Worker resource limits and process cleanup.
- Short OCR handling below five non-whitespace code points.
- Separation of successful short output from engine failure.
- Fail-closed privacy behavior before downstream analysis.

HTTP boundary tests include simulated OCR and privacy failures.
They do not establish production deployment acceptance.

## 3. Multilingual Quality Evidence

The previously executed representative synthetic evaluation
contains 80 text images and 20 negative controls.

| Language | Exact match | CER | WER |
|---|---:|---:|---:|
| English | 20/20 | 0.00% | 0.00% |
| Modern Standard Arabic | 8/20 | 43.24% | 55.00% |
| Egyptian Arabic | 13/20 | 19.93% | 22.92% |
| Mixed language | 8/20 | 38.86% | 42.00% |
| Overall | 49/80 | 24.93% | 29.75% |

Additional recorded results:

- OCR operations completed: 100/100.
- Execution errors: zero.
- Numeric exact matches: 40/48.
- URL exact matches: 16/16.
- Empty text outputs: 5/80.
- Correctly empty negative controls: 19/20.
- False readings: 1/20.
- Mean text latency: 1341.68 ms.
- Maximum text latency: 1689.78 ms.
- Container peak memory: 93.12 MiB.

These are historical evaluation results whose consistency
was verified in Step 467, not a newly executed evaluation.

Arabic and mixed-language recognition remain material risks.

## 4. Model and Configuration Recommendation

Retain the existing pinned Arabic and English Tesseract
assets and eng+ara PSM 3 configuration provisionally.

The earlier 240-image comparison recorded:

- Baseline exact matches: 129/240.
- tessdata_best exact matches: 143/240.
- Baseline CER: 26.01%.
- Candidate CER: 23.74%.
- Baseline P95 latency: 1405.29 ms.
- Candidate P95 latency: 1586.74 ms.
- Empty outputs: 32 for both models.

The candidate remains evaluation-only.

Automatic PSM 11 fallback is not recommended at this stage
because of additional latency and observed false readings.

No runtime model promotion or configuration change is
authorized by this report.

## 5. Separate BD-95 Privacy Integration Evidence

PR #163:
a1e431b4e3c40200d746964136aa47ec8fd7ff2c

Shared PII patternsVersion: 1.2.0.

Previously executed OCR privacy regression:

- OCR cases evaluated: 100.
- Affected marked outputs verified: 27/27.
- Arabic affected outputs: 3.
- Egyptian Arabic affected outputs: 4.
- Mixed-language affected outputs: 20.
- Outputs changed by scrubbing: 8.

The evidence belongs to the separate BD-95 integration branch.
It was checked for consistency during Step 467.

It is not evidence that version 1.2.0 has been merged into main.

The 27 affected outputs are not measured HTTP rejection counts.

Raw OCR remains separate from scrubbed analysis input.
External provider interactions in the integration evidence
are mocked.

The interim Unicode guard remains applicable on the current
main baseline until approved integration.

## 6. Evaluation Limitations

- Synthetic images rather than real user screenshots.
- Twenty independent representative reference texts.
- Correlated rendering variants and one font family.
- Repeated negative-control designs.
- Numeric evaluation limited to ASCII digit sequences.
- URL evaluation limited to tested normalized strings.
- No approved per-language production accuracy thresholds.
- No production capacity or worst-case resource guarantee.
- No comprehensive real-world PII detection guarantee.
- Percent-encoded URL and redirect privacy remain open.

## 7. Remaining Acceptance Conditions

Formal DS-T-014 closure remains conditional on:

- DS-T-002 and DS-T-003 dependency acceptance.
- Required DS-T-004 privacy integration acceptance.
- BD-95 integration and required CHG/X-13 authorization.
- Required Python/.NET normalization parity acceptance.
- H-01 privacy acceptance.
- H-06 engine, limits and image processing acceptance.
- Applicable OQ-03, OQ-09 and OQ-41 decisions.
- Agreed per-language quality acceptance thresholds.
- Authorized representative quality validation.
- Backend temporary storage and cleanup verification.
- Target Compose/VPS integration and resource checks in G9.
- Authorized reviewer approval.

## 8. Evidence

- DS-T-014_OCR_EVALUATION_REPORT.md
- OCR_PII_FINDINGS.md
- evidence/ds-ocr-representative-summary.json
- evidence/ds-t-014-final-verification-summary.txt
- PRIVACY_DISPOSITION_REGISTER.md
- PR #163: BD-95 integration evidence.
- PR #164: DS-T-002 closure review.
- PR #165: DS-T-003 closure review.
- PR #166: DS-T-004 acceptance review.

## 9. Final Disposition

The implemented local OCR baseline and its technical
regression evidence are available for acceptance review.

DS-T-014 remains In Progress until the outstanding
acceptance conditions are resolved.

No production readiness, final model promotion, H-01,
H-06, X-12 or X-13 closure is claimed.
