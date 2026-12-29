# DE-T-032 — Duplicate Detection and Real Threshold Calibration

## Document Control

| Attribute | Value |
|---|---|
| Project | Rasid |
| Track | Data Science |
| Related Task | DE-T-032 |
| Author | Amr Nabil |
| Version | 0.1 |
| Date | 2026-12-29 |
| Status | Proposed for DE and Data Owner Review |
| Final Threshold | Pending |
| Production Readiness | Not approved |

## 1. Purpose

This document defines the proposed annotation guidelines,
independent label validation process, adjudication procedure
and evaluation methodology for duplicate detection.

The acceptance requirement is at least 95% recall on an
approved, genuinely labeled sample.

No threshold or dataset is approved by this document.

## 2. Responsibilities

| Responsibility | Proposed Owner |
|---|---|
| Label validation | Amr Nabil — Data Science |
| Annotation guidelines | Data Science |
| Adjudication coordination | Amr Nabil |
| Independent second review | Data Owner nominee |
| Independent adjudication | Reviewer outside the original pair |
| Genuine data provision | Data Owner |
| Detector implementation | Data Engineering |
| Threshold evaluation | DE and DS |
| Final acceptance | Authorized decision owners |

Reviewer assignments must be confirmed before annotation.

## 3. Data Eligibility

The following restrictions apply:

- Genuine authorized records only.
- No synthetic pairs.
- No generated or fabricated labels.
- No automatically inferred ground-truth labels.
- No labels derived from similarity scores.
- No use of test_open for calibration.
- No use of test_egy for calibration.
- No leakage of frozen evaluation records or their duplicates.
- No raw sensitive data in Git or public evidence.
- Dataset provenance and version must be documented.

Pairs must originate from genuine records.

Artificial rewriting, translation or perturbation to create
additional duplicate pairs is prohibited.

## 4. Annotation Guidelines

### 4.1 Duplicate

Two records are duplicates when they express the same
underlying verifiable claim with equivalent material meaning.

Differences may include:

- Wording.
- Sentence structure.
- Spelling.
- Punctuation.
- Dialect.
- Language.
- Equivalent numerical representations.
- Equivalent measurement units.

The underlying proposition and material context must remain
equivalent.

### 4.2 Non-Duplicate

Records are non-duplicates when their underlying propositions
differ materially.

Relevant differences include:

- Different entities.
- Different events.
- Different time periods.
- Different locations.
- Materially different numerical quantities.
- Opposite polarity or negation.
- Different causal relationships.
- Different claim scope.
- Different assertion or uncertainty levels.

High textual similarity alone does not establish duplication.

### 4.3 Uncertain

Use Uncertain when a reliable decision cannot be made.

Possible causes include:

- Missing context.
- Ambiguous references.
- Incomplete records.
- Unresolved translation differences.
- Multiple overlapping claims.
- Conflicting metadata.
- Removal of decisive information during anonymization.

Uncertain records require adjudication.

They must never be automatically converted into negative labels.

## 5. Annotation Decision Process

Reviewers independently identify:

1. Subject.
2. Main assertion.
3. Relevant entities.
4. Event or action.
5. Time and location.
6. Numerical values and units.
7. Negation and modality.
8. Material contextual qualifiers.

Reviewers determine whether the same evidence would resolve
both propositions under equivalent conditions.

The annotation concerns claim equivalence, independently
of factual correctness.

A fact-check article and the claim it discusses must remain
distinguishable.

## 6. Independent Review

Each eligible pair receives two independent labels.

The following information must be hidden during annotation:

- Similarity scores.
- Embedding distances.
- Candidate thresholds.
- Detector predictions.
- Other reviewers' decisions.

Pair presentation order should be randomized.

Each reviewer provides a label and a concise reason code.

Original annotations must remain auditable.

## 7. Adjudication Protocol

| Reviewer A | Reviewer B | Action |
|---|---|---|
| Duplicate | Duplicate | Accept proposed label |
| Non-Duplicate | Non-Duplicate | Accept proposed label |
| Duplicate | Non-Duplicate | Adjudication |
| Non-Duplicate | Duplicate | Adjudication |
| Uncertain | Any | Adjudication |
| Any | Uncertain | Adjudication |

An independent adjudicator reviews disputed cases.

The adjudicator must not be one of the original two reviewers.

Amr Nabil coordinates adjudication from Data Science.

The final decision must include:

- Pair ID.
- Original decisions.
- Final decision.
- Decision rationale.
- Adjudicator identifier.
- Review timestamp.
- Annotation guideline version.

Unresolved cases remain excluded from binary evaluation
until resolved.

Their count, distribution and exclusion reasons must be reported.

## 8. Restricted Annotation Record

The proposed annotation record includes:

| Field | Description |
|---|---|
| pair_id | Opaque pair identifier |
| dataset_version | Immutable source version |
| split | Calibration or validation |
| stratum | Sampling category |
| reviewer_id | Reviewer identifier |
| label | Duplicate, Non-Duplicate or Uncertain |
| reason_code | Decision justification |
| reviewed_at_utc | Review timestamp |
| guideline_version | Applied guideline |
| final_label | Adjudicated label |
| adjudicator_id | Independent adjudicator |
| decision_reason | Final rationale |
| label_version | Frozen annotation version |

Pair-level records must remain in authorized restricted storage.

Only aggregate evidence and approved references may enter Git.

## 9. Sampling Methodology

The sample should cover:

- Arabic.
- Egyptian Arabic.
- English.
- Mixed-language content.
- High-similarity non-duplicates.
- Low-similarity duplicates.
- Near-threshold cases.
- Different sources and claim categories.
- Difficult and ambiguous cases.

Sampling methodology and eligibility criteria must be recorded.

The representative evaluation sample must remain separate
from deliberately enriched diagnostic samples.

Candidate generation misses must be considered before claiming
end-to-end recall.

## 10. Dataset Separation

Use independent datasets for:

1. Threshold calibration.
2. Final validation.
3. Diagnostic boundary analysis.

Split by record or connected claim family to prevent leakage.

No reversed pair, record or known claim family may overlap
between calibration and independent validation.

Record:

- Dataset version.
- Sampling seed.
- Split manifest.
- Eligibility checks.
- Leakage prevention evidence.
- Frozen label version.

If threshold tuning resumes after validation, a fresh independent
validation sample is required.

## 11. Threshold Calibration

The project architecture describes:

- Exact normalized matching.
- N-gram similarity.
- Embedding cosine similarity.

The current cosine threshold of 0.90 is a provisional heuristic.

It must not be treated as the final calibrated threshold.

Data Engineering should provide:

- Normalization rules.
- Similarity algorithm.
- Embedding model and revision.
- Candidate generation configuration.
- Threshold comparison operator.
- Score precision.
- Combined detector decision logic.

Evaluate candidate thresholds using the calibration sample.

For each candidate threshold, calculate:

- True Positives.
- True Negatives.
- False Positives.
- False Negatives.
- Recall.
- Precision.
- F1-score.

The proposed selection rule prioritizes thresholds satisfying
the recall requirement, followed by precision.

The tie-breaking policy requires DE confirmation.

Freeze the selected threshold before independent validation.

## 12. Evaluation Metrics

Duplicate is the positive class.

### Confusion Matrix

| Actual / Predicted | Duplicate | Non-Duplicate |
|---|---|---|
| Duplicate | TP | FN |
| Non-Duplicate | FP | TN |

### Recall

Recall = TP / (TP + FN)

### Precision

Precision = TP / (TP + FP)

### F1-Score

F1 = 2TP / (2TP + FP + FN)

Undefined metrics must be reported as N/A.

A sample containing zero reviewed positive pairs cannot establish
the required recall.

## 13. Acceptance Criteria

The required condition is:

Recall >= 0.95

Equivalent count-based verification:

100 * TP >= 95 * (TP + FN)

The positive support must be greater than zero.

Acceptance must use unrounded values.

The evaluation report must include:

- Number of reviewed pairs.
- Positive and negative support.
- Unresolved pair count.
- Confusion matrix.
- Exact recall.
- Precision.
- F1-score.
- Confidence interval.
- Frozen threshold.
- Dataset and label versions.

A 95% Wilson confidence interval is proposed for independent
observations.

For clustered claim families, use an appropriate cluster-aware
interval such as a claim-family bootstrap.

The confidence interval documents uncertainty and does not
introduce an additional acceptance threshold.

## 14. Near-Threshold Analysis

Define the diagnostic score band before inspecting outcomes.

Review:

- Pairs immediately below the threshold.
- Pairs exactly equal to the threshold.
- Pairs immediately above the threshold.
- False negatives.
- False positives.
- Sensitivity to threshold changes.
- Numerical rounding effects.
- Language-specific performance.

Diagnostic cases must not artificially inflate representative
evaluation metrics.

## 15. Error Analysis

Every false negative should be reviewed.

Potential causes include:

- Paraphrasing.
- Cross-language equivalence.
- Dialect differences.
- Normalization limitations.
- Candidate generation failures.
- Numerical variations.
- Embedding representation limitations.

Report candidate generation failures separately from scoring
failures.

Do not revise frozen labels solely because of detector errors.

## 16. Required Inputs from Data Engineering

- Genuine authorized candidate pairs.
- Dataset provenance.
- Dataset version.
- Sampling methodology.
- Detector implementation reference.
- Similarity scoring configuration.
- Current candidate thresholds.
- Independent reviewer assignment.
- Data Owner confirmation.
- Leakage prevention evidence.

## 17. Final Review Checklist

- [ ] Genuine dataset received.
- [ ] Data Owner authorization confirmed.
- [ ] Independent reviewers assigned.
- [ ] Annotation guidelines reviewed.
- [ ] Test Set isolation verified.
- [ ] Duplicate annotations completed.
- [ ] Adjudication completed or exclusions documented.
- [ ] Agreement statistics reported.
- [ ] Labels frozen and versioned.
- [ ] Calibration completed.
- [ ] Threshold frozen.
- [ ] Independent validation completed.
- [ ] Recall requirement satisfied.
- [ ] Near-threshold cases reviewed.
- [ ] False negatives analyzed.
- [ ] Final evidence reviewed.
- [ ] Final decision recorded.

## 18. Current Status

| Deliverable | Status |
|---|---|
| Annotation guidelines | Proposed |
| Adjudication protocol | Proposed |
| Evaluation methodology | Proposed |
| Genuine labeled pairs | Pending |
| Independent label validation | Pending |
| Threshold calibration | Pending |
| Independent evaluation | Pending |
| Final threshold acceptance | Pending |
| Production readiness | Not approved |

## 19. References

- [Rasid Architecture](../Rasid-Architecture-v1.0-Final.md)
- [DE Design](../data-engineering/design.md)
- [DE Tasks](../data-engineering/task.md)

## 20. Approval Boundaries

This document provides the proposed Data Science review
methodology for DE-T-032.

It does not approve any fabricated labels, dataset,
final threshold, production deployment or production readiness.

No runtime behavior or existing build gate is changed.
