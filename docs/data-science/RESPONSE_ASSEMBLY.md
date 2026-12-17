# Response Validation and Assembly

Task: DS-T-006. Status: In progress.

## Current behavior

- Load the current single-language 1.0.0 OpenAPI contract explicitly.
- Validate result enums, confidence, required fields, final agent states,
  list/string limits and route-specific ocrText.
- Reject nonfinite JSON numbers.
- Return detached results without retaining or logging response content.
- Build sources from selected indices in caller-supplied retrieved evidence.
  Never use sources proposed in the analysis fields.
- Deduplicate sources by (type, url or title), preserving selection order.
  Retain at most eight after deduplication.
- Enforce the five source-type URL policies from the contract.
- Require an explicit generic UserReports title; no production title is chosen.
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

## Evidence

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
- The final generic UserReports title remains TBD.
- Upstream rephrasing and real agent/retriever integration remain pending.
- Production analysis routes are not wired to these components yet.
- Empty-OCR orchestration belongs to the OCR/orchestrator tasks.
- B1 decisions remain provisional pending X-12. Bilingual output remains
  inactive pending measurement and team approval.
