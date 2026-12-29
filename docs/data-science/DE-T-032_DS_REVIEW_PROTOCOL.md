# DE-T-032 — Duplicate Detection and Real Threshold Calibration

## Document Control

| Attribute | Value |
|---|---|
| Project | Rasid |
| Track | Data Science |
| Related Task | DE-T-032 |
| Author | Amr Nabil |
| Version | 0.2 |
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

| Responsibility | Owner or Assignment Status |
|---|---|
| Label validation | Amr Nabil — Data Science |
| Annotation guidelines | Data Science |
| Adjudication coordination | Amr Nabil |
| Independent second review | Pending Data Owner nomination |
| Independent adjudication | Pending independent appointment |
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

The proposed deterministic tie-breaking policy is defined in Section 25.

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
the required recall. The additional sample adequacy requirements
in Section 23 apply before an acceptance recommendation.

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


## 21. Mawdoo3 Q2Q Dataset Suitability Decision

### 21.1 Dataset information

Dataset file reported by Data Engineering:

`q2q_similarity_workshop_v2.1.tsv`

| Attribute | DE-reported value |
|---|---:|
| Training pairs | 11,997 |
| Similar | 5,397 |
| Not Similar | 6,600 |
| Usage permission | Reported obtained by DE |
| Independent raw dataset verification | Pending |

These counts refer to the supplied DE inventory and have not
been independently reproduced by DS.

### 21.2 Scientific suitability assessment

The original Mawdoo3 Q2Q semantic similarity task defines
question equivalence through answer similarity.

Rasid duplicate detection requires equivalence of the
underlying verifiable claim while preserving material
meaning and context.

These labeling objectives are related but not interchangeable.

Answer equivalence does not establish identical claim identity.
Different answers do not independently establish that two
records represent different claims under the Rasid definition.

### 21.3 DS decision

**AUXILIARY BENCHMARK ONLY**

The existing Mawdoo3 Q2Q labels are unsuitable as automatic
ground truth for final Rasid duplicate threshold calibration.

The decision applies to both positive and negative labels.

- Similar must not be automatically mapped to Duplicate.
- Not Similar must not be automatically mapped to Non-Duplicate.
- Dataset usage permission establishes permitted access
  within its documented scope.
- Usage permission does not establish label validity.
- The Mawdoo3 test split must remain excluded from calibration.
- Auxiliary results must be reported separately.
- Auxiliary benchmark scores must not select, tune or approve
  the final Rasid threshold.

### 21.4 Potential future eligibility

Any future proposal to use genuine Mawdoo3 training records
for Rasid calibration requires a separate suitability review.

Requirements include:

1. Confirmation of claim-level applicability.
2. Confirmation of authorization for the intended processing.
3. Independent annotation under Rasid guidelines.
4. Blinding of the original Mawdoo3 labels.
5. Connected-component isolation.
6. Test-set leakage verification.
7. Dataset representativeness assessment.
8. Explicit approval of the resulting sample.

No such eligibility is granted by this protocol.

### 21.5 Scientific references

- [NSURL 2019 Shared Task 8: Semantic Question Similarity in Arabic](https://aclanthology.org/2019.nsurl-1.1/)
- [Mawdoo3 Q2Q Workshop Repository](https://github.com/mawdoo3/q2q_workshop)

## 22. Connected-Component Leakage Prevention

### 22.1 Graph construction

Construct an undirected graph over the complete eligible
pair inventory before any calibration or validation split.

- Each unique question or claim is a vertex.
- Each genuine pair creates an undirected edge.
- Include both positive and negative pair edges.
- Include conflicting and unresolved edges during grouping.
- Preserve the graph connectivity contributed by excluded
  annotations unless the entire affected group is quarantined.

Use stable question identifiers and a documented, versioned
normalization policy.

Preserve original record identity and normalization mappings.
Do not normalize away material numbers, entities, negation,
dates or semantic differences.

Merge connected groups that share an established claim family,
even when they have no exact question in common.

### 22.2 Repeated and reversed pairs

Define a canonical unordered pair identity:

`pair_key = (min(question_id_a, question_id_b), max(question_id_a, question_id_b))`

Detect:

- Repeated pairs.
- Reversed pairs.
- Conflicting original labels.
- Self-pairs.
- Repeated question identifiers.
- Normalization collisions.

Retain occurrence provenance in restricted storage.

Do not count repeated or reversed pairs multiple times in
the primary evaluation.

Do not generate new labeled pairs through transitive closure.

Connected-component membership establishes split isolation.
It does not establish duplicate labels.

### 22.3 Conflicting labels

Conflicting labels require independent human review.

Do not resolve conflicts through majority voting over
repeated records or through similarity scores.

Record original labels, review decisions and adjudication
outcomes without overwriting original evidence.

Unresolved conflicts remain excluded from binary evaluation
and included in the exclusion report.

### 22.4 Component-level assignment

All members of a connected component must remain together.

Random pair-level splitting is prohibited.

The assignment procedure must:

1. Construct the graph before splitting.
2. Identify connected components.
3. Merge components linked by known claim families.
4. Assign stable component identifiers.
5. Allocate complete components to one split.
6. Verify cross-split isolation.
7. Freeze the resulting manifest before threshold tuning.

Calibration, independent validation and diagnostic sets
must remain component-disjoint.

If a component is too large to permit a valid split, retain
the component intact and obtain additional independent data,
or quarantine it with documented justification.

Never break a component merely to achieve a target split ratio.

### 22.5 Frozen test protection

The authorized leakage process must check overlap against
test_open, test_egy and any applicable frozen external test split.

Exclude contaminated components from calibration and
independent threshold validation.

Frozen test content and labels must remain inaccessible
to threshold selection and annotation workflows.

### 22.6 Mandatory graph audit

Report:

- Raw pair count.
- Unique unordered pair count.
- Unique question count.
- Connected-component count.
- Largest component by questions and pairs.
- Largest component share of the inventory.
- Component size distribution.
- Repeated and reversed pair counts.
- Conflicting label count.
- Excluded and quarantined component counts.
- Exclusion reasons.
- Cross-split question overlap.
- Cross-split pair overlap.
- Cross-split claim-family overlap.

All cross-split overlap counts must be zero.

No empirical component statistics are claimed until DE
provides the authorized dataset and audit evidence.

## 23. Sampling and Statistical Validity

### 23.1 Statistical planning assumptions

The following are proposed statistical planning requirements
for review by DE and the Data Owner.

| Parameter | Proposed value |
|---|---:|
| Confidence level | 95% |
| Normal critical value | 1.96 |
| General proportion planning value | 0.50 |
| General margin of error | 0.05 |
| Expected recall for planning | 0.95 |
| Recall margin of error near 0.95 | 0.03 |
| Minimum effective validation pairs | 385 |
| Minimum effective positive support | 215 |
| Cluster bootstrap repetitions | 10,000 |
| Initial sampling seed | 42 |

These are planning assumptions, not observed dataset results
or previously approved project gates.

### 23.2 Minimum representative sample

The standard independent-proportion planning approximation is:

`n = ceil(z^2 * p * (1-p) / e^2)`

Using a conservative proportion of 0.50:

`n = ceil(1.96^2 * 0.50 * 0.50 / 0.05^2)`

`n = 385`

The proposed minimum is 385 effective independently
representative validation pairs.

This calculation concerns general proportion estimation.
Recall additionally requires sufficient genuine positive support.

### 23.3 Minimum positive support

Recall is conditional on genuine positive labels.

`positive_support = TP + FN`

For Wilson interval planning, define:

`h = z * sqrt(p*(1-p)/n + z^2/(4*n^2)) / (1 + z^2/n)`

At a planned recall of 0.95 and a target interval half-width
of approximately 0.03, with z = 1.96, the smallest integer
satisfying the planning calculation is 215.

The proposed validation requirement is therefore at least
215 effective genuine positive cases.

Both the general sample requirement and positive support
requirement must be satisfied independently.

These values do not guarantee a particular realized confidence
interval or prove a population recall above 95%.

The actual interval must always be calculated and reported.

### 23.4 Prevalence and sample expansion

Let pi denote the expected genuine duplicate prevalence
estimated from a separate authorized pilot.

The initial independent-pair planning estimate is:

`N = max(385, ceil(215 / pi))`

This is an expectation-based planning estimate.
Increase collection for uncertainty in prevalence, exclusions,
cluster dependence and unresolved labels.

Do not use the Mawdoo3 Similar label proportion to estimate
Rasid duplicate prevalence.

Any collection extension must follow a predeclared,
score-blind sampling plan.

Do not add selected positive cases after observing
validation performance.

### 23.5 Cluster dependence

Pairs within a claim family or connected component may
be statistically dependent.

For planning only, a preliminary equal-cluster-size
design effect may be estimated as:

`DEFF = 1 + (mean_cluster_size - 1) * ICC`

where ICC denotes the intracluster correlation estimated
from appropriate pilot observations.

`effective_sample_size = observed_sample_size / DEFF`

For unequal cluster sizes, use an appropriate cluster-aware
design calculation rather than relying on the simple approximation.

Estimate the effective positive support separately using
positive-bearing clusters and the positive outcome structure.

When no defensible dependence estimate exists, use a
conservative design with one randomly selected eligible
pair per independent component for the primary analysis,
with component selection probabilities proportional to
eligible pair counts when targeting pair-level recall.

Do not treat correlated records as independent observations.

If effective support cannot be established, report
Insufficient Evidence.

### 23.6 Representative sampling

Define the target Rasid population before selection.

Use probability-based component sampling with documented
selection probabilities and appropriate stratification.

Relevant strata may include:

- Language and dialect.
- Source category.
- Claim domain.
- Record length.
- Time period.

Preserve the target population distribution or use
documented inverse-probability weighting.

Record inclusion probabilities and report weighted
metrics when the sampling design requires them.

The primary evaluation must include eligible pairs missed
by candidate generation when measuring end-to-end recall.

### 23.7 Diagnostic sampling

Maintain a separate diagnostic sample that deliberately
covers:

- Near-threshold cases.
- High-similarity negatives.
- Low-similarity positives.
- Cross-language pairs.
- Difficult dialect and entity cases.

Diagnostic results must be reported separately.

Do not combine enriched diagnostic observations with
representative acceptance counts.

### 23.8 Confidence intervals

For independent, self-weighted observations, report the
two-sided 95% Wilson confidence interval.

For dependent observations:

1. Resample independent connected components within strata
   according to the declared sampling design.
2. Preserve all sampled observations within each selected
   component and preserve repeated selections.
3. Recompute design weights where required.
4. Recalculate recall and secondary metrics.
5. Repeat 10,000 times using a recorded seed.
6. Report the 2.5th and 97.5th percentiles.

Use a survey-design-compatible cluster bootstrap for
unequal-probability samples.

Record undefined replicates with zero positive support.

If sparse positive clusters or degenerate bootstrap results
prevent reliable interval estimation, report the limitation
and obtain additional independent observations.

Report raw support, effective support, independent cluster
count and the realized confidence interval.

The agreed project target remains observed recall >= 95%
on an approved, adequate representative validation sample.

A lower confidence-bound requirement would constitute a
separate decision and is not silently introduced here.

### 23.9 Statistical references

- [NIST confidence intervals for proportions](https://www.itl.nist.gov/div898/handbook/prc/section2/prc241.htm)

## 24. Reviewer Assignment and Label Freeze

### 24.1 Confirmed responsibilities

| Role | Assignment |
|---|---|
| Label Validation Owner | Amr Nabil |
| Adjudication Coordinator | Amr Nabil |
| First Reviewer | Pending explicit assignment |
| Independent Second Reviewer | Data Owner nomination pending |
| Independent Adjudicator | Pending independent appointment |

### 24.2 Mandatory start condition

**Labeling must not begin until all reviewer names and
responsibilities have been confirmed and recorded.**

The adjudicator must be independent of both original reviewers.

The coordinator may organize the process but must not
adjudicate a pair they originally labeled.

Reviewer identities must be recorded in authorized
restricted review records.

### 24.3 Label freeze

Before calibration:

- Complete independent labeling.
- Complete required adjudication.
- Record unresolved exclusions.
- Calculate raw agreement and disagreement counts.
- Report Cohen's kappa where interpretable.
- Freeze the label version.
- Record the label manifest checksum.
- Prevent score-informed changes to ground truth.

## 25. Threshold Selection and Reporting

### 25.1 Candidate evaluation

Freeze the detector version and scoring configuration
before threshold selection.

Use calibration data only to evaluate candidate cutoffs.

For higher-is-more-similar scores, apply the declared
inclusive rule:

`Duplicate if score >= threshold`

Confirm score direction and comparison semantics with DE.

Evaluate the actual combined detector, including normalized
exact matching, n-gram rules, embedding similarity and
candidate generation.

Do not approve a threshold solely from cosine scores
when other stages affect the final decision.

### 25.2 Deterministic selection rule

The following proposed policy applies to an inclusive
higher-is-more-similar threshold.

1. Retain candidate thresholds with calibration recall >= 95%.
2. Select the candidate with the highest precision.
3. If tied, select the candidate with the highest recall.
4. If still tied, select the highest numerical threshold.

Use unrounded metrics and the declared score precision.

For unequal-probability samples, use the predeclared
design-weighted metrics.

If no candidate satisfies the calibration target,
report that no qualifying threshold was found.

Never lower the recall target to obtain acceptance.

### 25.3 False positives and false negatives

Review all false negatives in the authorized evaluation set.

Categorize missed duplicates by:

- Candidate generation failure.
- Language or dialect.
- Paraphrasing.
- Entity resolution.
- Numerical representation.
- Semantic representation.
- Threshold boundary.

Review all false positives where feasible.

If false positives are numerous, use a documented
probability sample and report the sampling fraction.

Categorize false positives by:

- Shared topic with different claims.
- Shared entities with different events.
- Contradictory assertions.
- Different numerical facts.
- Temporal differences.
- Partial claim overlap.

Report aggregate error counts and rates by stratum.

Record incorrect duplicate suppression risk and
missed duplicate leakage risk.

Do not alter frozen labels because of detector disagreement.

### 25.4 Near-threshold review

Predeclare the diagnostic band width and score precision
before opening validation results.

Report cases:

- Below the threshold.
- Exactly equal to the threshold.
- Above the threshold.

Evaluate sensitivity to threshold changes using calibration
and diagnostic data only.

### 25.5 Independent validation

Before independent validation, freeze:

- Selected threshold.
- Comparison operator.
- Candidate generation configuration.
- Detector version.
- Model revision.
- Normalization policy.
- Dataset and annotation versions.
- Sampling and analysis plan.

Evaluate the frozen detector once on the independent
representative validation sample.

The primary acceptance result must use the full pipeline
within the declared measurement scope.

Threshold retuning after opening validation results
requires a new independent validation sample.

Previously examined validation data can never be reused
as independent final evidence for the revised threshold.

### 25.6 Decision outcomes

| Outcome | Condition |
|---|---|
| Meets Target | Adequate approved evidence and recall >= 95% |
| Below Target | Adequate approved evidence and recall < 95% |
| Insufficient Evidence | Invalid sampling, inadequate support, unresolved leakage or unreliable estimation |

The existing 0.90 heuristic remains provisional.

No final threshold is approved by this document.

## 26. Sampling Seed and Split Manifest

The proposed initial seed is 42.

The numerical seed is a reproducibility parameter,
not a quality criterion.

Do not search for seeds that improve measured performance.

Record separate deterministic seeds for split assignment,
sampling and bootstrap resampling.

The restricted split manifest must include:

- Manifest version.
- Source dataset identifier and version.
- Source file checksum.
- Eligibility rules.
- Normalization version.
- Canonical pair identifier.
- Opaque question identifiers.
- Claim-family identifier.
- Connected-component identifier.
- Split assignment.
- Stratum.
- Inclusion probability.
- Sampling weight.
- Random seed.
- Random generator and library version.
- Exclusion reason.
- Conflict and adjudication status.
- Label version.
- Creation timestamp in UTC.
- Responsible owner.

Publish only authorized aggregate statistics and
manifest checksums in Git.

The reproducibility audit must verify identical assignments
when rerun against identical frozen inputs and software versions.

## 27. Updated Acceptance Checklist

- [ ] Mawdoo3 Q2Q restricted to auxiliary benchmarking.
- [ ] Genuine Rasid data authorized.
- [ ] Reviewer assignments confirmed.
- [ ] Original labels hidden.
- [ ] Connected components constructed.
- [ ] Duplicate and reversed pairs audited.
- [ ] Conflicting labels reviewed.
- [ ] Cross-split question overlap equals zero.
- [ ] Cross-split pair overlap equals zero.
- [ ] Cross-split claim-family overlap equals zero.
- [ ] Sampling methodology frozen.
- [ ] Independent calibration and validation verified.
- [ ] Representative and diagnostic samples isolated.
- [ ] Minimum effective sample requirements evaluated.
- [ ] Confidence intervals documented.
- [ ] Threshold selection rule frozen.
- [ ] Independent validation performed.
- [ ] False positives and false negatives analyzed.
- [ ] Recall >= 95% evaluated without rounding.
- [ ] Final decision and evidence recorded.

## 28. Revision Summary

Version 0.2 addresses the Data Engineering review request.

The DS suitability decision restricts existing Mawdoo3 Q2Q
labels to auxiliary benchmarking.

All numerical planning assumptions and the proposed
threshold selection policy remain subject to DE and
Data Owner methodological review.

No synthetic pairs, fabricated labels, frozen test usage
or unverified threshold approval are authorized.

No actual calibration has been performed as part of
this documentation revision.
