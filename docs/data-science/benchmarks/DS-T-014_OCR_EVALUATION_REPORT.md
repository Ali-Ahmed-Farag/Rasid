# DS-T-014 - Multilingual OCR Evaluation Report

## 1. Executive Summary

This report evaluates local OCR for Rasid using English,
Modern Standard Arabic, Egyptian Arabic, and mixed-language text.

Status: Evaluation completed; model approval pending.

The current runtime and shared model assets remain unchanged.

## 2. Evaluation Methodology

- Local Tesseract 5.5.0 CPU execution.
- Three synthetic datasets with 80 images each.
- 60 reference texts across four language groups.
- Clean, small-font, low-contrast, and JPEG variants.
- Single-line and multiline bidirectional layouts.
- NFC normalization and whitespace normalization.
- Order-sensitive character and word error rates.
- Exact matches, empty outputs, errors, and latency.
- Offline containers with read-only model mounts.

## 3. Model Candidates

- Baseline: existing pinned Arabic and English assets.
- Candidate: official tessdata_best Arabic and English assets.
- Candidate revision: e12c65a915945e4c28e237a9b52bc4a8f39a0cec.
- Candidate license: Apache-2.0.
- Asset sizes, Git blob hashes, and SHA-256 hashes are recorded.
- Candidate assets are evaluation-only.

## 4. Overall Quality Results

| Dataset | Model | CER | WER | Exact | Empty | Mean ms |
|---|---|---:|---:|---:|---:|---:|
| Development | baseline | 29.83% | 32.10% | 44/80 | 15 | 1310.42 |
| Development | best | 27.67% | 30.86% | 49/80 | 15 | 1431.43 |
| Independent text | baseline | 22.50% | 28.88% | 50/80 | 9 | 1298.79 |
| Independent text | best | 21.07% | 26.46% | 52/80 | 9 | 1468.59 |
| Multiline layout | baseline | 26.48% | 31.40% | 35/80 | 8 | 1307.26 |
| Multiline layout | best | 23.48% | 27.80% | 42/80 | 8 | 1481.59 |

### Combined Exact Matches and Empty Outputs

| Model | Cases | Exact matches | Empty outputs |
|---|---:|---:|---:|
| baseline | 240 | 129 | 32 |
| best | 240 | 143 | 32 |

## 5. Language-Level Results

| Dataset | Language | Model | CER | WER | Exact | Empty |
|---|---|---|---:|---:|---:|---:|
| Development | english | baseline | 0.00% | 0.00% | 20/20 | 0 |
| Development | arabic | baseline | 28.01% | 32.50% | 11/20 | 5 |
| Development | egyptian | baseline | 35.83% | 39.58% | 9/20 | 7 |
| Development | mixed | baseline | 66.30% | 62.50% | 4/20 | 3 |
| Development | english | best | 0.00% | 0.00% | 20/20 | 0 |
| Development | arabic | best | 26.39% | 30.00% | 12/20 | 5 |
| Development | egyptian | best | 31.87% | 32.29% | 13/20 | 7 |
| Development | mixed | best | 62.77% | 70.31% | 4/20 | 3 |
| Independent text | english | baseline | 0.00% | 0.00% | 20/20 | 0 |
| Independent text | arabic | baseline | 26.50% | 26.72% | 14/20 | 5 |
| Independent text | egyptian | baseline | 20.40% | 21.30% | 15/20 | 4 |
| Independent text | mixed | baseline | 54.58% | 77.38% | 1/20 | 0 |
| Independent text | english | best | 0.00% | 0.00% | 20/20 | 0 |
| Independent text | arabic | best | 27.83% | 28.45% | 12/20 | 5 |
| Independent text | egyptian | best | 19.30% | 19.44% | 16/20 | 4 |
| Independent text | mixed | best | 47.08% | 65.48% | 4/20 | 0 |
| Multiline layout | english | baseline | 0.00% | 0.00% | 20/20 | 0 |
| Multiline layout | arabic | baseline | 43.71% | 44.35% | 5/20 | 4 |
| Multiline layout | egyptian | baseline | 43.78% | 48.57% | 6/20 | 4 |
| Multiline layout | mixed | baseline | 26.55% | 29.31% | 4/20 | 0 |
| Multiline layout | english | best | 0.00% | 0.00% | 20/20 | 0 |
| Multiline layout | arabic | best | 40.06% | 41.13% | 5/20 | 4 |
| Multiline layout | egyptian | best | 43.51% | 47.86% | 7/20 | 4 |
| Multiline layout | mixed | best | 17.51% | 18.10% | 10/20 | 0 |

## 6. Configuration Experiments

- Language ordering and page segmentation modes were compared.
- Autocontrast, cropping, and upscaling were evaluated.
- Inversion and dictionary settings were investigated.
- Arabic-only and English-only models were evaluated.
- No configuration demonstrated a clear overall advantage.
- Single-language execution is unsuitable as the default
  for unknown-language and mixed-language inputs.

## 7. Resource and Security Regression

| Model | Tests | Failures | Errors | Skipped | Peak MiB | OOM |
|---|---:|---:|---:|---:|---:|---:|
| baseline | 10 | 0 | 0 | 0 | 100.96 | 0 |
| best | 10 | 0 | 0 | 0 | 141.72 | 0 |

Resource measurements represent container-level cgroup peaks
under a 1024 MiB limit during focused regression tests.
They are not production capacity or worst-case measurements.

## 8. Privacy and Security

- Synthetic inputs were used throughout quality evaluation.
- Model evaluation ran without network access.
- Model assets were mounted read-only.
- Existing OCR validation and privacy regression tests passed.
- No production image retention was introduced.
- Passing regression tests is not a comprehensive security audit.

## 9. Findings

- The candidate reduced overall CER on all three datasets.
- English exact-match performance remained unchanged.
- Egyptian Arabic and mixed-language results generally improved.
- Standard Arabic regressed on independent single-line validation.
- Mixed-language WER regressed on the development dataset.
- Empty outputs remained unchanged across all three datasets.
- Candidate latency and measured memory consumption increased.

## 10. Limitations

- All datasets are synthetic and use DejaVu Sans.
- Image variants are correlated, not independent observations.
- Independent validation uses new texts but the same renderer.
- Real-world screenshots and representative fonts remain untested.
- Arabic and Egyptian recognition errors remain substantial.
- Mixed-language reading order remains a known limitation.
- Rendering support does not establish visual fixture correctness.
- No production accuracy threshold has been approved.
- Full production load and candidate startup integration remain unverified.

## 11. Technical Recommendation

Retain the current runtime model configuration.

Keep tessdata_best as a verified evaluation candidate.
Its aggregate improvement does not resolve empty outputs
or establish acceptable Arabic recognition quality.

Do not promote the candidate automatically.

Promotion requires representative validation, resource checks,
privacy review, and the applicable H-06 approval.

## 12. Evidence

- `../evidence/ocr/ds-ocr-baseline.log`
- `../evidence/ocr/ds-ocr-config-comparison.log`
- `../evidence/ocr/ds-ocr-diagnostics.log`
- `../evidence/ocr/ds-ocr-fixture-diagnosis.log`
- `../evidence/ocr/ds-ocr-language-isolation.log`
- `../evidence/ocr/ds-ocr-layout-baseline.log`
- `../evidence/ocr/ds-ocr-layout-best.log`
- `../evidence/ocr/ds-ocr-preprocessing.log`
- `../evidence/ocr/ds-ocr-regression-baseline.log`
- `../evidence/ocr/ds-ocr-regression-best.log`
- `../evidence/ocr/ds-ocr-tessdata-best.log`
- `../evidence/ocr/ds-ocr-validation-baseline.log`
- `../evidence/ocr/ds-ocr-validation-best.log`

## 13. Closure Status

Historical task status at evaluation time: In Progress.

Implementation and evaluation evidence are available.
Formal model acceptance, representative quality validation,
dependency closure, and integration approval remain pending.

## 14. Advisory Review Findings

Review date: 2026-12-25.

The advisory review independently recalculated the
recorded results from 480 paired evaluation records.
The OCR containers and model assets were not rerun
or independently verified during this review.

### Pooled Evaluation Metrics

| Metric | Baseline | Candidate |
|---|---:|---:|
| Exact match | 53.75% | 59.58% |
| CER | 26.01% | 23.74% |
| WER | 30.74% | 28.16% |
| P95 latency (ms) | 1405.29 | 1586.74 |
| Peak memory (MiB) | 100.96 | 141.72 |
| Empty outputs | 32 | 32 |

### Language-Level Exact Matches

| Language | Baseline | Candidate |
|---|---:|---:|
| English | 60/60 | 60/60 |
| Modern Standard Arabic | 30/60 | 29/60 |
| Egyptian Arabic | 30/60 | 36/60 |
| Mixed language | 9/60 | 18/60 |

The candidate corrected 17 previously incorrect images
but lost exact matches on three Standard Arabic images.

Both models returned empty results on the same 32 images.

### Follow-up Requirements

- Inventory existing H-06 boundary and integration tests.
- Verify the four-character and five-character OCR boundary.
- Distinguish successful short OCR output from engine failure.
- Evaluate PSM 11 as an experimental empty-output fallback.
- Measure false readings on images without text.
- Resolve bidirectional-mark PII findings with DE and Backend.
- Verify Python and .NET normalization parity.
- Verify fail-closed behavior and successful scrub effectiveness.
- Establish a privacy-preserving representative evaluation protocol.
- Agree on per-language acceptance thresholds before final testing.
- Validate resource limits and cleanup on the target environment.

### Review Disposition

The advisory review recommends merging the evaluation
artifacts while retaining the current runtime configuration.

This recommendation is not formal team approval.

The extended synthetic evaluation is complete.
Historical task status at evaluation time: In Progress.

Production image analysis remains subject to H-06,
H-01, dependency closure, and integration acceptance.

## 15. H-06 Boundary Validation

Status: Provisional DS-side boundary validation passed.

- 17 focused test methods passed.
- 11 decoder boundary and metadata tests.
- Five HTTP integration test methods.
- One multilingual bilingual-draft pipeline test method.
- Exact 10 MiB upload accepted.
- Upload exceeding 10 MiB by one byte rejected.
- Exact 4096-pixel longest side accepted.
- Longest side of 4097 pixels rejected.
- Exact 16,000,000 decoded pixels accepted.
- Excessive pixel counts rejected.
- Static JPEG, PNG and WebP accepted.
- Tested PNG metadata and JPEG EXIF removed.
- Four-character OCR output bypasses analysis.
- Five-character OCR output reaches analysis.
- English, Arabic and mixed-language boundaries verified.
- Simulated engine failure returns HTTP 500.
- Simulated privacy failure returns HTTP 422.
- Short successful OCR output remains distinct from failure.

Evidence:

- ../evidence/ocr/ds-h06-image-boundaries.log
- ../evidence/ocr/ds-h06-combined-tests.log

Limitations:

- HTTP tests use an in-process ASGI TestClient.
- Chunked request tests do not prove real network fragmentation.
- OCR outputs are mocked for exact character boundary tests.
- Simulated privacy failures do not prove redaction effectiveness.
- Backend temporary storage and cleanup require separate evidence.
- Target Compose/VPS capacity validation remains pending.
- H-06 limits remain provisional.
- No runtime behavior or API contracts were changed.

## 16. Corrected Experiment Evidence and Fallback Decision

An import-shadowing issue was identified during the fallback experiment.
The default working directory could override the experimental PYTHONPATH.
The affected scripts now use an isolated working directory and verify
the imported worker path.

The original affected logs are retained for audit purposes.
The verified reruns below supersede their experimental results.
The direct Tesseract diagnostic script does not use this import mechanism.
Baseline and tessdata_best model comparisons are unaffected by this issue.

### Configuration comparison

- baseline: CER=29.83%, WER=32.10%, exact=44/80, empty=15/80, mean latency=1232.01 ms.
- ara_psm3: CER=30.44%, WER=31.48%, exact=45/80, empty=15/80, mean latency=1267.09 ms.
- eng_psm6: CER=29.83%, WER=32.10%, exact=44/80, empty=15/80, mean latency=1324.61 ms.
- ara_psm6: CER=30.44%, WER=31.48%, exact=45/80, empty=15/80, mean latency=1239.19 ms.
- eng_psm11: CER=33.56%, WER=35.80%, exact=43/80, empty=18/80, mean latency=1232.20 ms.
- ara_psm11: CER=33.61%, WER=34.26%, exact=45/80, empty=18/80, mean latency=1317.88 ms.

### Language isolation

- arabic_only: CER=62.33%, WER=62.96%, exact=24/80, empty=15/80, mean latency=1148.78 ms.
- english_only: CER=61.06%, WER=76.23%, exact=20/80, empty=15/80, mean latency=1222.71 ms.

### Preprocessing comparison

- autocontrast: CER=29.83%, WER=32.10%, exact=44/80, empty=15/80, mean latency=1275.42 ms.
- content_crop: CER=30.22%, WER=32.41%, exact=42/80, empty=15/80, mean latency=1210.30 ms.
- crop_upscale: CER=32.50%, WER=35.49%, exact=37/80, empty=19/80, mean latency=1229.14 ms.
- single_line_psm7: CER=32.00%, WER=34.88%, exact=44/80, empty=18/80, mean latency=1278.39 ms.

### Verified PSM 11 fallback

- Text images: 240.
- Baseline empty outputs: 32.
- Recovered exact outputs: 5, all Arabic.
- Remaining empty outputs: 27.
- Exact matches: 129/240 to 134/240.
- CER: 26.0139% to 24.4306%.
- WER: 30.7443% to 29.0453%.
- Mean latency: 1309.46 ms to 1478.03 ms.
- No-text false readings: 0/20 to 2/20.
- No OCR execution errors.

### Proposed decision

Retain the current eng+ara PSM 3 runtime configuration.
Do not enable automatic PSM 11 fallback at this stage.
The observed recovery does not justify automatic adoption given
the additional latency and false readings on no-text fixtures.

### Limitations

The fallback experiment reuses previously inspected synthetic datasets.
The no-text suite contains repeated fixture designs.
Worker import verification is not direct Tesseract command tracing.
The corrected experiments used a rebuilt runtime image and verified
baseline traineddata checksums.
These results do not establish representative production accuracy.
Runtime fallback deadlines and memory impact remain unvalidated.
The proposed decision is not formal H-06 approval.

## Post-privacy-change runtime regression

All 10 real OCR integration test methods passed.

- Runtime: 15.406 seconds.
- Container memory peak: 102498304 bytes (97.75 MiB).
- Container memory limit: 1073741824 bytes (1024 MiB).
- OOM events: zero.
- Arabic and English baseline asset SHA-256 checks: passed.
- English, Arabic and mixed-language OCR regressions: passed.

The tests used the existing model-service container image with
the updated branch source mounted read-only.

Execution was isolated from external networks and providers.

This evidence establishes local OCR regression compatibility,
not production Compose/VPS acceptance or comprehensive Unicode
privacy enforcement across every external processing boundary.

The mixed-language OCR test validates extraction, not successful
end-to-end analysis of text containing blocked Unicode marks.

No matching Compose file was found in the inspected origin/main
reference. Target deployment acceptance remains pending.

## Representative synthetic mobile-message evaluation

Status: Completed; production acceptance pending.

### Methodology

- Fixed baseline Tesseract configuration.
- Verified Arabic and English model checksums.
- 20 distinct synthetic texts across four language groups.
- Four rendering variants per text.
- 80 text images and 20 negative controls.
- No exact text overlap with previous evaluation datasets.
- Offline execution with a 1 GiB container memory limit.
- No model changes or parameter tuning.

### Results

| Language | Exact | CER | WER | Numeric exact | URL exact | Empty | Unicode affected |
|---|---:|---:|---:|---:|---:|---:|---:|
| English | 20/20 | 0.00% | 0.00% | 12/12 | 4/4 | 0 | 0 |
| Arabic | 8/20 | 43.24% | 55.00% | 8/12 | 4/4 | 4 | 3 |
| Egyptian Arabic | 13/20 | 19.93% | 22.92% | 9/12 | 4/4 | 1 | 4 |
| Mixed | 8/20 | 38.86% | 42.00% | 11/12 | 4/4 | 0 | 20 |
| Overall | 49/80 | 24.93% | 29.75% | 40/48 | 16/16 | 5 | 27 |

### Operational results

- Completed OCR operations: 100/100.
- Execution errors: 0.
- Negative controls correctly empty: 19/20.
- False readings: 1/20.
- Mean text OCR latency: 1341.68 ms.
- Maximum text OCR latency: 1689.78 ms.
- Container peak memory: 97640448 bytes (93.12 MiB).
- OOM events: 0.

### Findings

English recognition was strong on this limited dataset.

Arabic and mixed-language recognition remain quality risks.
Numeric recognition was imperfect despite exact extraction
of the tested URL strings.

All 20 mixed-language outputs contained Unicode marks
covered by the interim privacy restriction.

The shared detection-only normalization proposal remains
important for avoiding unnecessary analysis rejection.

### Limitations

- Synthetic simulations, not real user screenshots.
- Only 20 independent reference texts.
- Repeated text across rendering variants.
- One font family and limited image conditions.
- Five negative controls are identical blank images.
- Numeric metrics cover ASCII digit sequences only.
- URL metrics cover normalized HTTP(S) strings only.
- Exact matches use evaluation normalization.
- Normalization is not a production PII operation.
- Unicode counts indicate affected raw OCR outputs,
  not observed end-to-end HTTP rejection counts.
- No real-world acceptance thresholds were approved.
- Container memory is not production capacity evidence.

### Technical disposition

Retain the current baseline provisionally.

Do not interpret this evaluation as production acceptance.

Further model tuning is deferred pending representative
authorized data and agreed acceptance thresholds.

Shared PII normalization, Python/.NET parity, H-01,
H-06 and target deployment verification remain pending.

Historical task status at evaluation time: In Progress.

### Evidence

- ../evidence/ocr/ds-ocr-representative.log
- ../evidence/ocr/ds-ocr-representative-summary.json
- ai/evaluation/ocr/representative-cases.json
- ai/scripts/evaluate_ocr_representative.py

## Backend review and conditional merge approval — PR #145

Backend approved merging PR #145 while keeping DS-T-014
In Progress.

### Interim Unicode privacy restriction

The current Unicode fail-closed policy is temporary.

Affected analysis requests fail entirely with HTTP 422
and error code pii_scrub_failed. The impact is not limited
to preventing external provider calls; it also affects
successful end-to-end analysis and Backend integration.

The representative synthetic evaluation identified
27 affected OCR outputs out of 80 text images, including
all 20 mixed-language outputs.

These are affected extraction outputs, not measured
end-to-end HTTP rejection counts.

Production acceptance remains blocked pending BD-95.

### Required follow-up after BD-95

- Integrate the approved Shared PII v1.2.0 implementation.
- Remove temporary rejection for inputs safely covered
  by the approved shared normalization solution.
- Preserve fail-closed behavior for unresolved privacy risks.
- Repeat affected OCR and integration regression cases.
- Verify Python/.NET parity.
- Perform target Compose/VPS verification during G9.

### Approval scope

Backend merge approval does not constitute approval of:

- H-01 privacy acceptance.
- H-06 image processing acceptance.
- OCR quality acceptance criteria.
- Production deployment readiness.
- Official DS-T-014 completion.

Historical task status at evaluation time: In Progress.

## Historical Technical Verification — 2026-12-26

Steps 467 and 468 completed the current-source regression.

All 10 real OCR integration tests and all 1110 full DS
regression test methods passed.

H-06, image validation, short OCR, asset integrity and
resource regression groups also passed.

Historical representative evaluation and separate BD-95
OCR privacy evidence were checked for consistency.

The current baseline remains unchanged.

See ../closure-reports/DS-T-014_CLOSURE_REVIEW.md for the consolidated
technical evidence, limitations and acceptance conditions.

Historical task status at evaluation time: In Progress.


## Current task disposition — 2026-12-30

DS-T-014: Complete (v1 technical).

The preceding evaluation records are historical evidence.

The current decision preserves the recorded limitations
of Arabic, Egyptian Arabic and mixed-language OCR.

Real screenshot validation and production quality thresholds
remain pending.

See ../closure-reports/DS-T-014_CLOSURE_REVIEW.md.
