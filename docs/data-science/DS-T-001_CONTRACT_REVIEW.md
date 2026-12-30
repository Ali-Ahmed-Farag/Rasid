# DS-T-001 Contract Review

## Review status

Backend 1 and Backend 2 approved the current contract baseline
through a unified Backend Lead review on 2026-12-25.
Reviewed revision: ec88129c57c0a69a039f7c808938448930739172.
The current 1.0.0 baseline is frozen; subsequent changes require CHG.
See the final acceptance record below.
B1 decisions remain provisional pending X-12.

## Deliverables

| Artifact | Purpose |
|---|---|
| ai/openapi.yaml | Current single-language 1.0.0 contract |
| ai/stub-responses/ | Six fictional success and ten error examples |
| ai/drafts/1.1.0-draft/openapi.yaml | Separate bilingual measurement proposal |
| ai/drafts/1.1.0-draft/stub-responses/ | Six draft success and ten error examples |
| ai/tests/ | Contract and fixture validation |
| ai/requirements-contract.txt | Direct validation dependency versions |

Examples are fictional integration fixtures, without evaluation meaning.
Backend 2 retains ownership of BE-T-004 and its executable development stub.

## Residual TBD and decisions

These entries record existing uncertainty. They introduce no new policy.

| Topic | Current handling | Review or dependency |
|---|---|---|
| Repository layout | ai/ is provisional | TD-AI-02 remains pending |
| B1 decisions | Preserve provisional status | X-12 team decision |
| Bilingual activation | 1.0.0 stays current; draft is inactive | Measurement and team approval, C-DS-55 through C-DS-63 |
| Invalid X-Request-Id | Valid GUID and absent-header behavior documented | Approved: invalid headers return 400 |
| Error details | Optional and unconstrained in the schema | Unresolved; accepted as non-blocking by Backend |
| UserReports title | Fixed generic title required | Confirm exact shared copy without inventing it |
| Unavailable activeModel | Actual modelSlug required when available | Agree startup/degraded representation |
| Image policy | Provisional limits documented | H-06 remains PROPOSED_PENDING_APPROVAL |
| Providers and models | None selected by these artifacts | Preserve existing decision dependencies |
| Contract freeze | Draft prepared with current version 1.0.0 | Backend-approved baseline freeze; changes require CHG |

## Compatibility findings

- Backend accepts plain strings and localized objects.
- Existing Backend stub emits bilingual summary and reasons.
- Tolerant Backend parsing does not establish approval to activate bilingual AI.
- Backend stub authenticates health and omits version.
- Current DS contract exempts health and includes version.
- Sending a key to an exempt route remains compatible.
- Backend health DTO currently reads status and activeModel.
- Backend HTTP timeouts of 25s/80s differ from internal AI budgets of 20s/70s.
- Internal budgets and caller timeouts are separate controls.
- No Backend files have been changed by the DS work.

## Verification evidence

User terminal output confirms twenty passing unittest methods.
The test suite validates schemas and fictional examples only.
The initial error-fixture test helper had a reference-resolution defect;
it was corrected before the successful combined run.

## Remaining acceptance work

- Backend 2 review of routes, fields, errors and examples.
- Review unresolved values without silently promoting pending decisions.
- Broaden contract boundary checks where acceptance criteria require them.
- Verify semantic rules during their owning implementation tasks.
- Record Git commits after review of the changes.
- Finish transcription of all task records into the persistent progress file.

## Runtime and semantic limits

Schema validation alone does not establish PII removal, source provenance,
normalization, safe fetching, content-free logging or temporary-file cleanup.
It does not establish explanation quality or absence of HTML, Markdown,
URLs and phone numbers in generated prose.

The empty-OCR fixture verifies an example. Actual OCR threshold behavior
requires implementation and runtime tests.

No service, integration, latency, token or model evaluation results are claimed.

## PR #57 compatibility corrections

The current 1.0.0 contract and inactive 1.1.0-draft now reject
whitespace-only summaries, reasons, source titles and extracted string items.

Both contracts limit returned source titles to 300 Unicode code points,
matching the observed Backend MaxTitleLength implementation.
This records implementation compatibility, without promoting B1 decisions
or resolving X-12. Source assembly must normalize titles appropriately.

Five regression methods cover both contract versions, nonblank strings
and source-title boundaries including non-BMP Unicode characters.

The complete contract suite passed 25 test methods before this update.
The existing 20-method results above remain historical evidence.
These are schema and fixture tests, without running-service integration.

Contract versions remain unchanged because the documented Phase 0 freeze
is still pending. The bilingual draft remains inactive.

The correction is recorded under the Git commit subject
`fix(ds): align contract string constraints with Backend validation`.
Resolve the resulting hash using Git history.

DS-T-001 remains in progress. No task completion or contract approval
is inferred from this correction.

## 2026-12-19 DS-T-001 Arabic fixture correction

### Scope and changes

- Replace the corrupted Arabic summaries in six current examples and
  their six inactive bilingual draft counterparts.
- Write new fictional Egyptian Arabic copy based on the existing
  English meaning. Original lost characters are not recoverable.
- Preserve the draft English text and all other existing fixture data.
- Restore Arabic text in the contract compatibility and display tests.
- Add two regression methods that pin scenario-specific Arabic text
  and preserve the draft English text.
- Add a separate fictional UX preview with two reasons and a clearly
  fictional KnowledgeBase source without a URL.
- Keep the standard fixture sets at 16 examples each.
- Preserve the OpenAPI documents, contract versions and draft status.

### Verified Windows evidence

- Environment reported by the user is Windows and Python 3.11.8.
- Tested base is 1e4fb55d5b7b383d588c4dbb90c0e9c1f7bf7dca
  with the uncommitted Arabic correction applied.
- No implementation commit or correction PR exists at this checkpoint.
- Focused command passed both test methods:
  python -B -X utf8 -m unittest discover -s ai/tests -p "test_contract_fixture_text.py" -v
- Full command discovered 317 methods, with 316 passed, zero failed
  and one skipped:
  python -B -X utf8 -m unittest discover -s ai/tests -p "test_*.py" -q
- The full suite includes current and draft OpenAPI validation.
- Skipped method:
  test_live_server_logging.LiveServerLoggingTests.test_live_server_preserves_trace_and_excludes_sensitive_content
- Declared reason:
  Live socket inheritance requires POSIX; run in the Linux test container.
- python -m pip check passed.
- git diff --check passed.
- Starlette emitted an httpx deprecation warning. No dependency change
  was made in this correction.
- The corrected revision has not yet been verified in the locked Linux
  test container. Historical Linux results apply to their own revisions.

### Acceptance and remaining work

| Field | Current evidence or next action |
|---|---|
| Task and scope | DS-T-001 fictional contract examples and their regression coverage |
| Arabic example integrity | Both new regression methods passed on Windows |
| Contract validity | Both document validation tests passed in the full Windows suite |
| Remaining DS work | Review current contract differences and residual TBD entries, record the correction commit and PR, and update acceptance evidence |
| Backend 2 dependency | Review routes, fields, errors and examples for BE-T-004 and record the outcome |
| Backend 1 dependency | Review contract differences and establish the reviewed contract reference |
| UX review | Review the newly written Egyptian Arabic example copy |
| Task status | In progress because contract acceptance work remains |
| Complete condition | Original contract acceptance criteria and required reviews are evidenced, with residual decisions explicitly recorded |
| Later verification | Verify the corrected revision on Linux during DS-T-020 evidence preparation |
| Later integration | Real Backend integration belongs to DS-T-019. Bilingual activation retains its existing measurement and approval requirements |

The fictional UX preview is
ai/tests/fixtures/ux/suspicious-with-source.json.
Its source and confidence value are invented for rendering only.
Do not use it as retrieved evidence, training data or evaluation evidence.

This correction does not establish provider readiness, PII integration,
model quality or task completion. No team approval is inferred from
the project review, existing merges or passing tests.

The earlier transcription TODO is superseded by the existing
"Original task acceptance records" and "Task-record transcription
checkpoint" sections in IMPLEMENTATION_PROGRESS.md.

## 2026-12-19 PR #68 merged Linux verification

### Tested revision and environment

- Correction PR https://github.com/Ali-Ahmed-Farag/Rasid/pull/68
- Implementation commit 15194152a1f93f11447e368dc7b8ff85b06fe8e7
- Verified merge and tested revision
  433398529ab79120df6cf66ea23e6b659d15e999
- GitHub Codespaces Linux with Docker 29.9.2-2
- Container Python 3.11.18
- Dockerfile ai/Dockerfile.test
- Dependency lock ai/requirements-test.lock.txt
- Lock SHA-256 4a00212a6ea6559fb77db2b662b6232d8fad43e062357a04fd69ebb115737485
- Image tag rasid-ai-test:pr68-4333985
- Docker image inspect .Id
  sha256:44c1c3ba26881bf896ce1451263709b88df82dfa46962584e17a46defdaaf632

### Reproduction

```bash
docker build --file ai/Dockerfile.test --tag rasid-ai-test:pr68-4333985 ai
docker run --rm --network none rasid-ai-test:pr68-4333985 python --version
docker run --rm --network none rasid-ai-test:pr68-4333985 python -m pip check
docker run --rm --network none rasid-ai-test:pr68-4333985
```

### Verified results

User terminal evidence records 317 tests in 7.279 seconds.
All 317 passed with zero failures, errors or skips.
The live-server socket inheritance test and both OpenAPI document
validation tests passed. pip check reported no broken requirements.
The checkout was clean after verification.

Docker reused the dependency installation layer from its build cache.
Application and test layers were rebuilt from the tested revision.
This does not establish a fresh download of every dependency.

External networking was disabled during the test run.
Local loopback remained available for the live-server test.
The Starlette httpx deprecation warning remained visible without
failing the suite. Dependencies were not changed.

### Acceptance and remaining work

The Arabic correction is merged and verified on Windows and Linux.
This supersedes the earlier absence of Linux evidence for this revision.
The preceding dated correction section retains the Windows evidence.

DS-T-001 remains In progress. Remaining DS work includes reviewing
contract differences and residual TBD entries and recording acceptance.
Backend 2 review for BE-T-004, Backend 1 contract-reference review and
UX review of the newly written Arabic copy remain to be evidenced.

Complete requires the original contract acceptance criteria and required
reviews with evidence. Merge and test success do not imply approval.

This manual run contributes reproducible evidence for DS-T-020.
Automated Python CI wiring and other DS-T-020 deliverables remain.
No task-register status changes are made by this documentation update.
DS-T-023 and DS-T-011 have not started.


## 2026-12-25 Final contract acceptance

- Reviewed main revision: ec88129c57c0a69a039f7c808938448930739172.
- Backend 1 and Backend 2: approved through unified Backend Lead review.
- Approved artifacts: ai/openapi.yaml (1.0.0) and current stub-responses.
- Invalid X-Request-Id behavior: HTTP 400 accepted.
- No Backend implementation changes requested.
- Current contract baseline frozen; subsequent changes require CHG.

### Accepted residual decisions

The following remain unresolved but do not block Backend acceptance:

- Optional error.details payload shape.
- Exact fixed UserReports title.
- Unavailable activeModel representation.

### Approval boundaries

- B1 decisions remain provisional pending X-12.
- The bilingual 1.1.0-draft remains pending measurements and approval.
- DS-T-019 retains separate integration acceptance requirements.
- No independent UX approval is claimed.
- No production model, provider or privacy approval is inferred.

### Verification and closure

The reviewed main revision passed Backend, Data Engineering and
Data Science CI following PRs #132 and #127.

The closure change updates contract description and acceptance
documentation without changing the API schema or fictional fixtures.

Earlier dated pending-review statements are historical and are
superseded by this acceptance record.

DS-T-001 closure is subject to successful closure verification and merge.


## CHG-11 — Public Source and UserReports privacy constraints

| Attribute | Value |
|---|---|
| Change ID | CHG-11 |
| Registration date | 2026-12-30 |
| Owner | Amr Nabil — Data Science |
| Affected tracks | Data Science, Backend, Data Engineering |
| Related tasks | DS-T-001, DS-T-006, DE-T-060 |
| Shared contract | C-DE-14 |
| Pull request | #169 |
| Implementation revision | 7940867298a1ee654ee36f891759526e7bf96602 |
| Backend content approval | Mohamed, 2026-12-30 |
| DE closure confirmation | Approved by Ali Ahmed Farag, 2026-12-30, PR #169 |
| Change classification | Response schema constraint tightening |

### Frozen baseline

The current OpenAPI 1.0.0 baseline was frozen following
Backend review on 2026-12-25.

This numbered change records the amendment to that baseline
implemented in PR #169.

### Previous behavior

- Public Source objects did not explicitly prohibit extra properties.
- The exact generic UserReports title remained unresolved.
- Response assembly required a caller-supplied generic title.

### Approved change

1. Set Source.additionalProperties to false.
2. Restrict public Source objects to type, title and url.
3. Require the following fixed UserReports title:

   `بلاغات مستخدمين مجهولي الهوية تمت مراجعتها`

4. Preserve the existing null URL requirement for UserReports.
5. Preserve the 300-character maximum title length.
6. Reject noncanonical UserReports title overrides.
7. Exclude internal evidence identifiers and private report content.

### Affected artifacts

- ai/openapi.yaml
- ai/drafts/1.1.0-draft/openapi.yaml
- ai/rasid_ai/sources.py
- ai/rasid_ai/retrieval_evidence.py
- Associated contract, retrieval and privacy regression tests.

### Localization responsibility

- Qdrant stores the approved fixed Arabic title.
- Data Science emits the canonical Arabic title.
- Backend selects the localized title using Accept-Language.
- UI displays the Backend-provided title.

The English display text is:

`Reviewed anonymized user reports`

No additional Qdrant payload field is introduced.

### Compatibility assessment

The change narrows the set of valid response objects.
Previously accepted extra properties and noncanonical titles
can now fail validation.

No endpoint, request field or public evidence identifier is added.
Existing conforming responses remain valid.

The current contract version remains 1.0.0 in the implementation.
The bilingual draft remains separate and inactive.

### Verification evidence

- Shared DE schema and DS consumer compatibility: 17/17.
- UserReports privacy regression: 4/4.
- Combined focused regression: 382/382.
- Official DS CI run: 52669663973.
- Tested revision: 7940867298a1ee654ee36f891759526e7bf96602.
- Main suite: 1165 tests, 1152 passed and 13 skipped.
- OCR suite: 10/10 passed.
- Backend, Data Engineering and Data Science CI succeeded.

The 13 ONNX-dependent tests require execution with the
necessary dependencies before production acceptance.

### Approval boundaries

Backend approved the change content subject to numbered
registration under the existing contract freeze.

This entry records that registration.

This change does not activate B1, approve X-12, close H-01,
H-04 or H-05, or establish production readiness.

No remaining privacy risk is accepted by this change.

### CHG-11 — Data Engineering confirmation

On 2026-12-30, Data Engineering confirmed compatibility
with completed DE-T-060 implementation and agreed
C-DE-14 boundaries.

DE recorded no objection to CHG-11 for the DS public
response contract.

The public Source schema remains separate from the
DE Qdrant payload contract.

No Qdrant payload fields or Point identity changes
are introduced by CHG-11.

Source approval remains fail-closed.

Actual source provenance, licensing, attribution
and display permission remain mandatory.

This confirmation supports scoped DS-T-006 v1
technical closure only.

It does not approve X-12, activate B1, close H-01,
H-04 or H-05, authorize external providers or
establish production readiness.

Final PR #169 synchronized-head verification and
review remain required before merge.
