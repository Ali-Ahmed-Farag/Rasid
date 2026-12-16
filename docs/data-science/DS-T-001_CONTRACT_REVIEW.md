# DS-T-001 Contract Review

## Review status

Prepared for Backend 2 review. Approval has not been received.
DS-T-001 remains in progress.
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
| Invalid X-Request-Id | Valid GUID and absent-header behavior documented | Backend 2 review of invalid-header behavior |
| Error details | Optional and unconstrained in the schema | Backend 2 review of payload shape |
| UserReports title | Fixed generic title required | Confirm exact shared copy without inventing it |
| Unavailable activeModel | Actual modelSlug required when available | Agree startup/degraded representation |
| Image policy | Provisional limits documented | H-06 remains PROPOSED_PENDING_APPROVAL |
| Providers and models | None selected by these artifacts | Preserve existing decision dependencies |
| Contract freeze | Draft prepared with current version 1.0.0 | Required review and Phase 0 freeze |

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

User terminal output confirms thirteen passing unittest methods.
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
