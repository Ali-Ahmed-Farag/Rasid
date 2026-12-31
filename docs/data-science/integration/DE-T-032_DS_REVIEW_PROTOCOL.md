# DE-T-032 — Duplicate Detection and Real Threshold Calibration

## Document Control

| Attribute | Value |
|---|---|
| Project | Rasid |
| Track | Data Science |
| Related Task | DE-T-032 |
| Author | Amr Nabil |
| Version | 0.4 |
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

- [Rasid Architecture](../../Rasid-Architecture-v1.0-Final.md)
- [DE Design](../../data-engineering/design.md)
- [DE Tasks](../../data-engineering/task.md)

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

### 22.1 Separate leakage groups and statistical clusters

Two distinct grouping systems are required.

#### A. Record-overlap groups

Purpose: prevent cross-split record and question leakage.

Construct an undirected graph over the complete eligible
record inventory before assigning any split.

- Each unique question or record is a vertex.
- Every genuine pair contributes an undirected edge.
- Positive and negative pairs both contribute edges.
- Conflicting and unresolved edges retain their connectivity.
- Versioned normalization and stable identity mappings apply.
- Preserve material entities, dates, quantities and negation.

Connected components of this graph define record-overlap
groups for split isolation.

Merge groups linked by independently established claim-family
membership before final split assignment.

The resulting indivisible units are called leakage groups.

#### B. Claim-family statistical clusters

Purpose: statistical dependence assessment and uncertainty
estimation.

Claim families represent records sharing an underlying
semantic claim under the approved Rasid definition.

Membership must be established through authorized claim
identity evidence or independent human review.

Negative pair edges do not establish shared claim-family
membership.

A record-overlap group may contain multiple independent
claim families.

A connected component must never automatically become a
semantic label or statistical claim family.

#### C. Relationship between grouping systems

| Property | Leakage group | Claim-family cluster |
|---|---|---|
| Purpose | Split isolation | Statistical dependence |
| Includes negative pair edges | Yes | No automatic linkage |
| Defines semantic equivalence | No | Reviewed claim relationship |
| Controls split assignment | Yes | Must remain within one split |
| Default bootstrap unit | No | Yes, subject to dependence audit |

Store separate leakage_group_id and claim_family_id fields.

Retain endpoint-level claim-family identifiers for pairs
spanning two distinct claim families.

For genuine duplicate pairs, both endpoints must have
consistent adjudicated family membership.

Investigate inconsistent family assignments before analysis.

If new family evidence creates cross-split overlap after
assignment, invalidate the affected split and rebuild it
before calibration or validation.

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

### 22.4 Leakage-group assignment and giant components

Assign complete leakage groups before any threshold tuning.

Random pair-level splitting is prohibited.

The procedure must:

1. Construct the complete record-overlap graph.
2. Identify its connected components.
3. Merge components sharing established claim families.
4. Generate stable leakage group identifiers.
5. Freeze the split allocation algorithm and seed.
6. Assign every leakage group to exactly one split.
7. Verify cross-split isolation.
8. Freeze the resulting split manifest.

Calibration, independent validation and diagnostic samples
must remain leakage-group-disjoint.

#### Predeclared giant-component policy

Before accessing labels or detector outcomes, document:

- Maximum planned split capacity.
- Permitted allocation imbalance.
- Minimum independent group requirements.
- Allocation algorithm and deterministic tie-breaking.
- Giant-component handling policy.

Classify a component as giant for planning purposes when
its size prevents the frozen allocation constraints from
being satisfied.

Use largest-first allocation by eligible unique pair count.

Resolve equal component sizes using the frozen seeded order.

Process each component as an indivisible unit.

Assign it to an eligible split with the greatest remaining
planned capacity.

Use the seeded split order to resolve remaining ties.

If the allocation is infeasible:

1. Preserve the component intact.
2. Document the failed allocation constraints.
3. Obtain additional independent eligible groups or revise
   the allocation plan through documented approval before
   accessing outcomes.
4. Generate a new versioned split manifest.

Do not break a giant component to satisfy a split ratio.

Do not exclude a component because of its labels, scores,
difficulty or effect on measured results.

Any exclusion requires a predeclared eligibility rule,
documented rationale and a population coverage assessment.

If no valid representative split can be constructed,
report Insufficient Evidence.

Post-outcome selective component exclusion is prohibited.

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

#### Overall effective validation requirement

Two independent proposed adequacy requirements apply:

- Overall effective validation pairs >= 385.
- Effective genuine positive support >= 215.

Both gates must pass independently.

The overall requirement concerns representative validation
coverage. The positive requirement concerns recall estimation.

Neither requirement substitutes for the other.

Section 23.5 defines the reproducible calculation.

The proposed floors remain subject to approval of the
executable sampling and analysis plan.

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

### 23.5 Statistical dependence and effective support

Connected leakage groups determine split isolation.
Claim-family structure determines the primary statistical
dependence assessment.

The two identifiers must remain distinct.

#### Overall effective validation sample size

##### 1. Required inputs

Freeze and retain:

- Sampling-frame version and split manifest.
- Unique eligible adjudicated validation pair identifiers.
- Stratum and leakage-group identifiers.
- Claim-family and statistical dependence-block identifiers.
- Sampling inventory sizes and allocated draw counts.
- Pair inclusion probabilities and final analysis weights.
- Sampling seed, exclusions and nonresponse records.
- Dependence assumptions and sensitivity parameters.

Use representative validation observations only.
Exclude diagnostic samples and repeated draw duplicates.

Let I denote the eligible analysis set.

`n_raw = |I|`

Require finite, strictly positive analysis weights.

Under the proposed complete-response design:

`w_i = 1 / pi_hi`

Any approved nonresponse adjustment must be documented,
reproducible and included in the final analysis weights.

##### 2. Overall Kish effective sample size

Calculate across all unique eligible validation pairs:

`W = sum_i(w_i)`

`Q = sum_i(w_i^2)`

`n_kish_all = W^2 / Q`

The unequal-weight design effect is:

`DEFF_weight = n_raw / n_kish_all`

Kish effective sample size captures unequal weighting.
Statistical dependence requires a separate adjustment.

##### 3. Cluster-adjusted effective sample size

Use a conservative outcome-independent planning rule
unless an alternative is approved before evaluation.

Construct mutually exclusive statistical dependence blocks
from reviewed claim-family membership.

Combine overlapping family dependencies into a single
analysis block unless an approved multiway dependence
method explicitly accounts for those relationships.

Leakage groups must not automatically become statistical
dependence blocks.

Assume independent blocks and full within-block correlation
for this conservative planning calculation.

For each dependence block c:

`W_c = sum(w_i for i in block c)`

Calculate:

`Q_cluster = sum_c(W_c^2)`

`DEFF_cluster = Q_cluster / Q`

`n_cluster_all = n_kish_all / DEFF_cluster`

Equivalently:

`n_cluster_all = W^2 / Q_cluster`

This accounts for unequal block sizes and unequal
observation weights without applying the weight
adjustment twice.

The calculation is a conservative planning proxy under
the stated dependence model.

It does not establish the actual design-based variance
of every estimated outcome.

If independence between blocks cannot be justified,
require an approved alternative dependence model or
report Insufficient Evidence.

##### 4. Final effective sample size

Calculate:

`n_effective_all = min(n_raw, n_kish_all, n_cluster_all)`

Under the stated conservative block model:

`n_effective_all = W^2 / Q_cluster`

The proposed overall adequacy gate is:

`n_effective_all >= 385`

Equivalent unrounded comparison:

`W^2 >= 385 * Q_cluster`

Never round effective sample sizes upward.

##### 5. Reproducible calculation procedure

1. Freeze the eligible validation analysis set.
2. Deduplicate repeated selections by pair identifier.
3. Verify exactly one sampling stratum per pair.
4. Reconstruct pair inclusion probabilities.
5. Validate final analysis weights.
6. Validate the dependence-block manifest.
7. Calculate W, Q and each W_c.
8. Calculate Q_cluster and both design effects.
9. Calculate raw, Kish and cluster-adjusted support.
10. Apply the 385 overall effective-pair requirement.
11. Calculate positive-only support separately.
12. Apply the 215 effective-positive requirement.
13. Record both independent outcomes and calculation inputs.

Verify the following mathematical bounds:

`0 < n_effective_all <= n_kish_all <= n_raw`

`n_effective_all <= number_of_independent_blocks`

If every observation forms its own independent block,
the cluster design effect equals one.

If all observations form a single dependence block,
the conservative effective sample size equals one.

##### 6. Reporting requirements

Report:

- Raw unique eligible pair count.
- Overall Kish effective sample size.
- Independent statistical block count.
- Weight and cluster design effects.
- Cluster-adjusted effective sample size.
- Final effective validation sample size.
- Raw and effective genuine positive support.
- Both adequacy gate outcomes.
- Exclusions, unresolved observations and limitations.

The approximate ICC-based design effect in Section 23.5.F
is for preliminary planning and sensitivity analysis.

Do not apply it again to the conservative block-adjusted
calculation.

These calculations do not replace confidence intervals,
representativeness assessment or design-compatible
variance estimation.

The 385 and 215 floors remain planning requirements.
No observed statistical adequacy is claimed.

#### A. Raw positive support

`n_positive = TP + FN`

Raw positive support counts unique adjudicated positive pairs.

Repeated sampling draws do not create additional independent
ground-truth observations.

#### B. Weight-adjusted support

For a weighted sample, calculate Kish effective positive
support using the positive observations only.

`n_kish_positive = (sum(w_i))^2 / sum(w_i^2)`

The sums include only unique genuine positive pairs.

This adjustment captures unequal weighting but does not
independently correct for within-family dependence.

#### C. Cluster-adjusted support

Estimate weighted recall using the approved sampling design.

Let R denote estimated recall.

Let V_design(R) denote the estimated variance incorporating
the actual sampling design, weights and claim-family dependence.

For a non-degenerate interior recall estimate:

`n_variance_positive = R * (1 - R) / V_design(R)`

Use the following conservative proposed planning rule:

`n_effective_positive = min(n_positive, n_kish_positive, n_variance_positive)`

Report all three values separately.

When R equals zero or one, or the design variance is zero
or unreliable, the variance-ratio expression is undefined.

Do not substitute an infinite effective sample size.

Use a pre-approved conservative cluster-based assessment
or report Insufficient Evidence.

#### D. Conservative family-level fallback

For reviewed positive pairs grouped into independent
claim families, define:

`W_g = sum of positive pair weights within family g`

A conservative family-level support diagnostic is:

`n_family_positive = (sum(W_g))^2 / sum(W_g^2)`

This treats within-family observations as fully dependent.

Use it as a predeclared conservative support assessment
when its assumptions are justified.

It must not replace the required confidence-interval analysis.

#### E. Cross-family dependence

A negative pair may involve two distinct claim families.

Record both endpoint family identifiers.

For statistics involving cross-family pairs, including
precision and false-positive rates, use a dependence-aware
method supporting overlapping or dyadic observations.

A naive single-family bootstrap is insufficient when
observations share multiple family identifiers.

When dependence cannot be modeled reliably, report the
limitation and withhold the affected statistical conclusion.

#### F. Pilot planning

For approximately equal cluster sizes, DEFF may initially
be estimated using:

`DEFF = 1 + (mean_cluster_size - 1) * ICC`

Use pilot-based estimates and a suitable unequal-size
method where applicable.

Estimate positive and overall design effects separately.

Do not assume that the number of connected leakage groups
equals the number of independent claim families.

### 23.6 Representative sampling and PPS design

#### A. Target population

The proposed primary estimand is pair-level performance
over eligible unique genuine Rasid pairs within the
declared evaluation frame.

Define the target population, coverage and inclusion rules
before sampling.

An evaluation restricted to retrieved candidates must be
reported as candidate-conditional performance.

#### B. Sampling method

The proposed design is two-stage Probability Proportional
to Size sampling with replacement at the leakage-group level.

Apply sampling only after split assignment.

Sampling a leakage group does not imply that all records
inside it belong to the same statistical claim family.

Within each predeclared stratum h, let:

- M_hg = eligible unique pair count in leakage group g.
- M_h = sum of M_hg over eligible groups in stratum h.
- d_h = fixed number of independent draws in stratum h.

Each pair belongs to exactly one sampling stratum.

If a leakage group contributes pairs to multiple strata,
retain its original split assignment and use the eligible
group-by-stratum pair counts.

#### C. Group selection probability

For each draw:

`p_hg = M_hg / M_h`

For d_h independent draws with replacement, the probability
that a group is selected at least once is:

`pi_hg = 1 - (1 - p_hg)^d_h`

Group draw probability and group inclusion probability
must be reported separately.

#### C.1 Combined leakage-group inclusion across strata

Let H_g denote the set of strata containing eligible
pairs belonging to leakage group g.

Within each stratum h:

`p_hg = M_hg / M_h`

Where:

- M_hg is the eligible unique pair count for group g in h.
- M_h is the total eligible unique pair count in h.
- d_h is the fixed number of independent draws in h.

For strata where group g is absent, p_hg equals zero.

Under sampling with replacement:

`P(no selection of g in h) = (1 - p_hg)^d_h`

Under independent sampling across strata:

`P(group g never selected) = product_h((1 - p_hg)^d_h)`

Therefore, the combined inclusion probability is:

`pi_g = 1 - product_h((1 - p_hg)^d_h)`

Equivalently:

`pi_g = 1 - product_h(1 - pi_hg)`

A zero-draw stratum contributes a factor of one.

A single-stratum leakage group reduces to its original
stratum-specific inclusion probability.

The calculation requires a frozen inventory, fixed draw
allocations and independent with-replacement sampling.

Adaptive allocation or dependent sampling across strata
requires an approved joint-selection derivation.

#### C.2 Group and pair weighting

For an estimand concerning uniquely included groups
with observable group-level attributes:

`w_g = 1 / pi_g`

For pair-level estimands, including duplicate recall,
retain the inclusion probability from the pair's
own sampling stratum:

`pi_hi = 1 - (1 - 1/M_h)^d_h`

`w_hi = 1 / pi_hi`

Never replace the unconditional pair inclusion probability
with the combined leakage-group inclusion probability.

Never multiply group weights by unconditional pair
inclusion weights.

Doing so would double-count the group selection stage.

Group inclusion does not imply observation of every
eligible pair belonging to that group.

The primary recall estimator retains unique sampled
pairs and their pair-level weights.

#### C.3 Variance estimation and resampling

Record stratum-specific and combined leakage-group
inclusion probabilities in the audit manifest.

For group-level estimands, use combined inclusion
probabilities and their joint-inclusion structure
or design-compatible replicate weights.

For distinct groups g and k:

`A_g = product_h((1 - p_hg)^d_h)`

`A_k = product_h((1 - p_hk)^d_h)`

`A_gk = product_h((1 - p_hg - p_hk)^d_h)`

Their joint inclusion probability is:

`pi_gk = 1 - A_g - A_k + A_gk`

This assumes one selected group per draw and the
specified sampling independence assumptions.

For distinct pairs i and j within stratum h:

`pi_hij = 1 - (1 - q_hi)^d_h - (1 - q_hj)^d_h + (1 - q_hi - q_hj)^d_h`

For pairs from independently sampled distinct strata h and k:

`pi_ij = pi_hi * pi_kj`

Sampling-design dependence and claim-family statistical
dependence must be assessed separately.

Preserve the original global leakage-group identifier
across strata.

Do not count the same group as independent merely
because it contributes observations to multiple strata.

For family-aware resampling:

1. Preserve original stratum allocation information.
2. Preserve global group and claim-family identifiers.
3. Preserve cross-stratum statistical dependence blocks.
4. Construct design-compatible replicate weights.
5. Recompute weighted metrics within every replicate.
6. Document the target of statistical inference.

Combined group inclusion weights cannot substitute
for claim-family-aware pair-level variance estimation.

Verify positive joint inclusion probabilities wherever
required by the selected variance estimator.

When the required joint probabilities are zero,
unsupported or numerically unstable, require an approved
alternative variance procedure or report Insufficient Evidence.

#### C.4 Reproducibility checks

Retain the following audit inputs:

- M_hg, M_h and d_h.
- p_hg and pi_hg.
- Combined pi_g.
- Pair probabilities q_hi and pi_hi.
- Group and pair weighting definitions.
- Frozen frame version and sampling seed.
- Draw multiplicities.
- Replicate-weight construction and analysis seed.

Verify:

`max_h(pi_hg) <= pi_g <= min(1, sum_h(pi_hg))`

For every sampled pair i belonging to group g:

`0 < pi_hi <= pi_g <= 1`

Use numerically stable probability calculations.

These inclusion rules preserve the original split
assignment and cross-split leakage restrictions.

#### D. Pair selection probability

After selecting group g, select one eligible unique pair
uniformly within its stratum-specific inventory.

Pool restoration applies after each draw.

Conditional pair probability:

`P(i | g,h) = 1 / M_hg`

Unconditional per-draw pair probability:

`q_hi = p_hg / M_hg = 1 / M_h`

Unique pair inclusion probability after d_h draws:

`pi_hi = 1 - (1 - q_hi)^d_h`

The formula assumes independent draws and a frozen frame.

#### E. Repeated draws and annotation

Repeated selections are sampling events, not additional
genuine pair observations.

Annotate each unique pair once under the independent
review protocol.

Record draw multiplicity separately.

Do not count the same pair multiple times as independent
positive support.

#### F. Sampling weights

The proposed primary estimator uses unique sampled pairs
with inverse inclusion probability weights:

`w_hi = 1 / pi_hi`

Apply each unique pair weight exactly once.

Do not combine draw multiplicity with these weights.

When all pairs have identical inclusion probabilities,
the common weight cancels from ratio estimates.

Unequal stratum sampling fractions require appropriate
design weighting.

#### G. Weighted recall

Define:

- y_i = 1 for an adjudicated genuine duplicate, otherwise 0.
- a_i = 1 when the detector flags a duplicate, otherwise 0.

Weighted true positives:

`TP_w = sum(w_i * y_i * a_i)`

Weighted false negatives:

`FN_w = sum(w_i * y_i * (1 - a_i))`

Weighted recall:

`Recall_w = TP_w / (TP_w + FN_w)`

For weighted acceptance evaluation:

`100 * TP_w >= 95 * (TP_w + FN_w)`

Require a positive denominator and adequate effective support.

Report raw confusion counts alongside weighted estimates.

Use corresponding weighted definitions for precision
and F1-score.

#### H. Sampling adequacy and unresolved labels

Predeclare sampling draw counts and account for repeated
draws, exclusions, prevalence and family dependence.

For a uniform stratum, expected unique pair coverage is:

`E[unique_h] = M_h * (1 - (1 - 1/M_h)^d_h)`

A draw count is not equivalent to unique sample size.

Document unresolved and excluded observations by stratum.

Assess nonresponse and exclusion bias before applying
the final estimator.

Do not silently assume unresolved pairs are missing at random.

If exclusions materially undermine representativeness,
report Insufficient Evidence.

#### I. Scope of inference

The stated inclusion probabilities are conditional on the
frozen sampling frame within each allocated split.

They do not correct for biased population construction
or unrepresentative split allocation.

Claims beyond this frame require a justified selection
design covering the intended target population.

Document coverage discrepancies and limit conclusions
when necessary.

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

### 23.8 Confidence intervals and family-aware resampling

For independent, self-weighted validation observations,
report a two-sided 95% Wilson confidence interval.

For dependent observations, use claim-family-aware
uncertainty estimation.

Leakage groups must not automatically be substituted
for claim-family statistical clusters.

For duplicate recall:

1. Identify independent positive-bearing claim families.
2. Preserve all sampled positive observations belonging
   to each selected family.
3. Resample whole independent claim families with replacement
   under the approved analysis design.
4. Preserve dependence across strata when a family spans
   multiple sampling strata.
5. Apply design-compatible replicate weights.
6. Recompute weighted recall for every replicate.
7. Use 10,000 replicates and a separately recorded seed.
8. Report the 2.5th and 97.5th percentiles when the
   percentile method is justified.

The bootstrap implementation must account for the actual
PPS selection and weighting scheme.

Predeclare whether the analysis targets finite-frame
design uncertainty or population-level family variation.

A simple family bootstrap with unchanged sampling weights
must not be assumed to reproduce complex PPS design variance.

For complex designs, document the selected survey-compatible
replication method and its justification before labeling.

For cross-family negative pairs, evaluate a suitable
dyadic or multiway dependence-aware variance estimator
before reporting uncertainty for precision and related metrics.

Report:

- Raw positive support.
- Weighted positive total.
- Weight-adjusted effective positive support.
- Cluster-adjusted effective positive support.
- Number of positive-bearing claim families.
- Number of leakage groups.
- Sampling and bootstrap seeds.
- Undefined bootstrap replicate count.
- Realized confidence interval.
- Variance estimation method.

Degenerate estimates, unreliable variance estimates or
insufficient independent family support must be documented.

Do not report a degenerate bootstrap interval as proof
of perfect population recall.

The project target remains observed recall >= 95% on an
approved adequate representative sample.

No additional lower confidence-bound acceptance condition
is introduced by this protocol.

### 23.9 Separate calibration sample planning

The proposed 385 effective validation pairs and 215
effective positive observations apply specifically
to independent validation.

They are not automatically calibration sample requirements.

The calibration sample size remains pending a separate
statistical planning decision.

Before any labeling begins, DS, DE and the Data Owner
must approve and record a calibration sampling plan.

The plan must specify:

- Target calibration population.
- Expected genuine duplicate prevalence.
- Source and language coverage.
- Candidate threshold range.
- Number and density of candidate cutoffs.
- Required precision of calibration estimates.
- Minimum effective calibration positive support.
- Minimum effective calibration negative support.
- Expected claim-family dependence.
- Expected exclusion and repeat-draw rates.
- Available genuine authorized observations.
- Sampling method and draw counts.
- Stability assessment for the selected threshold.
- Required independent claim-family coverage.
- Statistical justification for the chosen sample size.
- Any predeclared sample expansion rules.

Use prior authorized evidence or conservative assumptions
when genuine pilot estimates are unavailable.

Do not derive the sample size from the original Mawdoo3
label distribution.

Any pilot requiring new annotation must itself be covered
by a separately approved reviewer and sampling plan.

Calibration sample adequacy must be evaluated separately
from independent validation sample adequacy.

An inadequate calibration sample cannot support a final
threshold recommendation even when the numerical recall
target appears satisfied.

**Calibration sample size approval is mandatory before
the labeling phase begins.**

### 23.10 Statistical references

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

### 24.3 Operational readiness gate

Labeling is blocked until all of the following are recorded:

- Named first reviewer.
- Named independent second reviewer.
- Named independent adjudicator.
- Confirmation of reviewer independence.
- Confirmed Label Validation Owner.
- Confirmed Adjudication Coordinator.
- Approved calibration sample size and sampling plan.
- Approved validation sampling plan.
- Approved data eligibility and access scope.
- Frozen leakage grouping and allocation rules.
- Approved statistical variance methodology.

Amr Nabil is confirmed as Label Validation Owner and
Adjudication Coordinator.

These responsibilities do not automatically authorize
independent adjudication of his own labels.

The Data Owner remains responsible for nominating the
independent second reviewer.

Current labeling status: BLOCKED pending readiness evidence.

### 24.4 Label freeze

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
- Record-overlap component identifier.
- Leakage group identifier.
- Endpoint claim-family identifiers.
- Statistical cluster identifier where applicable.
- Giant-component classification.
- Allocation eligibility decision.
- Split assignment.
- Stratum.
- Stratum population size.
- Eligible group size.
- Fixed draw count.
- Group per-draw probability.
- Group inclusion probability.
- Pair per-draw probability.
- Pair inclusion probability.
- Draw multiplicity.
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

## 28. Additional Methodology Checklist

- [ ] Leakage groups separated from statistical clusters.
- [ ] Negative edges excluded from automatic family inference.
- [ ] Giant-component handling rules frozen before outcomes.
- [ ] Calibration sample size independently approved.
- [ ] Validation sample size independently approved.
- [ ] First and second reviewers confirmed.
- [ ] Independent adjudicator confirmed.
- [ ] PPS replacement policy recorded.
- [ ] Selection and inclusion probabilities verified.
- [ ] Weighting implementation independently checked.
- [ ] Effective positive support calculated.
- [ ] Family-aware uncertainty estimation verified.
- [ ] Cross-family dependence addressed.
- [ ] Split manifest reproducibility verified.
- [ ] Diagnostic sample isolation verified.

## 29. Revision Summary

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


### Version 0.3

This revision addresses the second Data Engineering review.

The methodology now explicitly separates record-overlap
leakage control from claim-family statistical dependence.

It also defines:

- Predeclared giant-component handling.
- Separate calibration sample planning.
- PPS sampling with replacement.
- Group and pair inclusion probabilities.
- Unique-pair inverse-probability weighting.
- Weighted recall.
- Effective positive support.
- Family-aware uncertainty estimation.
- Mandatory reviewer readiness conditions.

Mawdoo3 Q2Q remains AUXILIARY BENCHMARK ONLY.

No synthetic pairs, fabricated labels or frozen test
calibration data are permitted.

No actual empirical calibration has been performed.

No dataset-specific statistical results are claimed.

No final threshold is approved.

No runtime behavior is modified.

The approved project recall target remains at least 95%.

### Version 0.4

- Explicit overall Kish effective sample size.
- Conservative cluster-adjusted effective support.
- Reproducible 385 effective validation-pair verification.
- Separate 215 effective-positive support requirement.
- Combined cross-stratum leakage-group inclusion.
- Distinct group-level and pair-level weights.
- Joint inclusion and variance estimation requirements.

This revision provides methodological clarification only.

Data Owner authorization, independent reviewer nomination,
adjudicator appointment and executable sampling-plan
approval remain pending.

No labeling, empirical calibration, measured recall,
final threshold, DE-T-032 closure or production
readiness is approved by this revision.
