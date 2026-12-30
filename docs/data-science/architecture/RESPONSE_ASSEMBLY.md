# Response Validation and Assembly

Task: DS-T-006. Status: Complete (v1 technical), effective upon authorized PR #169 merge.

## Current behavior

- Load the current single-language 1.0.0 OpenAPI contract explicitly.
- Validate result enums, confidence, required fields, final agent states,
  list/string limits and route-specific ocrText.
- Require exactly messageAnalyzer, linkChecker, factResearcher and
  verdictWriter at both runtime response boundaries.
- Accept only Succeeded, Failed or Skipped for their final states.
- Reject nonfinite JSON numbers.
- Return detached results without retaining or logging response content.
- Build sources from selected indices in caller-supplied retrieved evidence.
  Never use sources proposed in the analysis fields.
- Deduplicate sources by (type, url or title), preserving selection order.
  Retain at most eight after deduplication.
- Enforce the five source-type URL policies from the contract.
- Use the approved fixed UserReports title `بلاغات مستخدمين مجهولي الهوية تمت مراجعتها`.
- Normalize extracted links: lowercase scheme/host, remove userinfo and
  fragment, preserve path/query, deduplicate in appearance order and keep five.
  Normalization does not authorize fetching; H-05 remains mandatory.
- Trim reasons, claims, phones and entities to their contractual list limits.
- Reject overlong explanations for upstream rephrasing; do not cut words.
- Cap image OCR at 20000 Unicode code points.
- Reject common Markdown markers, HTML delimiters, explicit scheme URLs,
  www markers and unsupported control characters in display text.
- Exclude extra analysis/extracted fields when assembling the response.
- Fail with the established internal_error without echoing invalid content.

## Historical initial-implementation evidence

Final Windows/Python 3.11.8 run: 187 tests discovered, 186 passed and one
POSIX-only live-server test skipped. pip check passed.

Independent Linux/Python 3.12.16 verification of the earlier review archive:
all 183 tests passed using the locked dependencies.

Review then identified deferred failure for incomplete contracts. Eager
schema and local-reference checks were added with four regression tests.
The final Windows run includes this correction. No Linux rerun of that
correction is claimed.

The implementation checkpoint is recorded under the Git commit subject
`feat(ds): validate and assemble contract-bound analysis responses`.

## Integration boundaries and remaining work

- Retrieved evidence must be supplied by trusted retrieval/feed adapters.
  List membership alone does not establish actual retrieval or source quality.
- ThreatFeed URLs must identify public source pages, not malicious targets.
  Authentic source-page provenance requires adapter integration.
- DE patterns and cases remain necessary for phone detection and claim
  scrubbing. Formatting checks are not a PII detector.
- Display checks deliberately accept a conservative text subset. They do not
  prove absence of every URL representation or establish factual support,
  explanation language quality or completeness.
- UserReports requires a null URL and the approved Arabic title.
- Backend selects the localized title using Accept-Language.
- UI displays the title received from Backend.
- Public sources contain only type, title and url.
- Internal evidence identifiers and report content remain private.
- Source provenance, licensing and display permissions remain mandatory.
- Upstream rephrasing and real agent/retriever integration remain pending.
- Production analysis routes are not wired to these components yet.
- Empty-OCR orchestration belongs to the OCR/orchestrator tasks.
- B1 decisions remain provisional pending X-12. Bilingual output remains
  inactive pending measurement and team approval.

## 2026-12-19 DS-T-006 final-agent field correction

### Runtime correction

A shared final-agent validator now requires exactly these four keys:

- messageAnalyzer
- linkChecker
- factResearcher
- verdictWriter

Values must be strings equal to Succeeded, Failed or Skipped.
Reject extra keys, missing keys, renamed keys and invalid containers.
Assembly rejects invalid agents before constructing sources.
ResponseContract applies the same check before serializing the result.

The public failure remains internal_error without echoing payload content.
The valid output remains detached from the input.

### Verified evidence

The tested implementation working tree is based on
eb8d5b05743c97a4f8f576d7cca34a1e3c596599.

Command bash ai/scripts/run_ci_tests.sh completed in Codespaces.
Container Python was 3.11.18.
All 351 tests passed in 8.232 seconds, without failures, errors or skips.
Seven new test methods exercise both boundaries, including text, link and
image responses for extra and missing fields.

Tests cover a renamed field with four total keys, invalid containers,
invalid/nonfinal states, detached output and rejection before source assembly.
The three existing failure-detection checks passed.
pip check and git diff --check passed.

The image identifier printed by the runner was
sha256:33238bce19fc78d32f1b8e4281b46eb640f58ec98e3d6b269570583f369290bd.

The locked test runner used external networking disabled with loopback
available. Documentation changes followed the successful implementation run.
Earlier Windows and archive results remain historical checkpoints.

### Contract alignment and remaining acceptance

This change tightens runtime rejection. The published OpenAPI schemas
still allow additional agent properties and are not changed here.
Review any schema tightening with the contract owners under DS-T-001.
This record does not claim a contract freeze or team approval.

DS-T-006 remains In progress. Trusted retrieval-to-source conversion,
real cleaning integration and upstream
explanation handling remain outstanding.

Empty-OCR routing remains with DS-T-013/014.
The assembler does not establish source provenance or PII safety.

Complete requires the original DS-T-006 acceptance criteria and evidence
for its remaining source and integration obligations.
DS-T-011 remains Not started.

## 2026-12-19 retrieval/source integration helper

See ../components/retrieval/RETRIEVAL_SOURCES.md and the dated progress record for request-local
selection and source projection.
The locked Linux run passed 372 tests without failures, errors or skips.
Actual governance approval, DE contracts, model/adapter integration and
semantic support of explanations remain outstanding.
The task remains In progress.

## 2026-12-30 — Authorized v1 technical closure

Backend and Data Engineering approved the scoped
DS-T-006 v1 technical closure.

CHG-11 records the approved public Source schema
tightening and fixed UserReports title.

DE confirmed compatibility with DE-T-060 and
C-DE-14, with no objection to CHG-11.

Public sources contain only type, title and url.

UserReports uses the approved canonical Arabic title
and a null URL.

Internal identifiers and private report content
remain excluded.

Source approval remains fail-closed.

The DE Qdrant payload contract and Point identity
are not changed by CHG-11.

Source provenance, licensing, attribution and
display permission remain mandatory per source.

Actual rights/display evidence is required before
real sources are admitted or displayed.

Real DE cleaning, Retrieval/Agent integration,
semantic evidence support and B1/X-12 remain
separate follow-ups.

Earlier In Progress records are historical.

See ../closure-reports/DS-T-006_ACCEPTANCE_REVIEW.md and the final
closure record in IMPLEMENTATION_PROGRESS.md.

Closure is effective upon authorized merge of
PR #169 following final CI and reviewer confirmation.

No production-readiness approval is implied.
