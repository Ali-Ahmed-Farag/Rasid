# Rasid Data Science Implementation Progress

## Scope

Owner: Amr Nabil.
Service: rasid-ai.
Task scope: DS-T-001 through DS-T-024.
Working branch: feat/ds-t-013-orchestrator.

The existing Data Science implementation plan defines the tasks,
dependencies, deliverables and acceptance criteria. This file records
implementation evidence and does not replace that plan.

## Current checkpoint on 2026-12-19

The active correction branch is fix/ds-t-001-arabic-fixtures.
The verified main base is
1e4fb55d5b7b383d588c4dbb90c0e9c1f7bf7dca.
PR #67 is merged and its merge commit is an ancestor of this base.

DS-T-001 through DS-T-010 have merged implementation changes.
Their task acceptance remains separate from merge status.
The task register retains its existing statuses.
DS-T-011 has not started.

The dated correction evidence at the end of this file records the
current verification. Earlier checkpoints remain historical evidence.

## Status definitions

- Not started: no implementation evidence recorded.
- In progress: implementation or repository inspection has started.
- Blocked: a named dependency prevents further dependent work.
- Awaiting review: local acceptance checks passed and review is pending.
- Complete: acceptance criteria and required reviews are verified.

## Task register

| Task | Title | Status |
|---|---|---|
| DS-T-001 | Contract Baseline & OpenAPI | Complete |
| DS-T-002 | Service Skeleton + Config + Health | Complete |
| DS-T-003 | No-Content Logging & Observability | Complete |
| DS-T-004 | PII Scrub Integration + Fail-Closed | Complete (v1 technical), H-01 Pending |
| DS-T-005 | Safe URL Fetcher H-05 | Complete (v1 technical) |
| DS-T-006 | Response Schema + Sources Assembler | Complete (v1 technical) |
| DS-T-007 | RAG Retriever + Alias/VectorSize | Complete (v1 technical) |
| DS-T-008 | LLM Provider Adapter | Complete (v1 technical) |
| DS-T-009 | messageAnalyzer | Complete (v1 technical) |
| DS-T-010 | linkChecker | Complete (v1 technical) |
| DS-T-011 | factResearcher | Complete (v1 technical) |
| DS-T-012 | verdictWriter + Unsure Policy | Complete (v1 technical) |
| DS-T-013 | Orchestrator + Agent Isolation | Complete (v1 technical) |
| DS-T-014 | OCR Module | Complete (v1 technical) |
| DS-T-015 | Baselines | Not started |
| DS-T-016 | Embedding Retrieval Evaluation | Not started |
| DS-T-017 | Evaluation Harness + ModelQualityReport | Not started |
| DS-T-018 | Human Explanation Evaluation | Not started |
| DS-T-019 | Integration Tests with Backend | Not started |
| DS-T-020 | CI Test Contributions | In progress |
| DS-T-021 | Security/Privacy Review Package | Not started |
| DS-T-022 | Runbook + Handoff + Release Evidence | Not started |
| DS-T-023 | Prompt & Release Registry | In progress |
| DS-T-024 | Data Issue Reporting Loop | Not started |

## DS-T-001

### Dependencies

No dependency prevents starting.
Backend 2 contract review is required.

### Deliverables

- Current single-language contract at ai/openapi.yaml.
- Fictional examples at ai/stub-responses/.
- Safe, Suspicious, Dangerous and Unsure examples.
- Failed-agent and empty-OCR examples.
- Examples for all ten established error codes.
- Residual TBD and compatibility review records.
- Separate 1.1.0-draft bilingual contract and measurement examples.

The ai/ path remains provisional pending TD-AI-02.

### Acceptance criteria

- Document all established endpoints, fields, enums and errors.
- Include health alongside the three analysis routes.
- Preserve route-specific ocrText behavior.
- Introduce no unsupported fields or decisions.
- Explicitly record unresolved values and decisions.
- Provide examples that Backend 2 can use for BE-T-004.
- Validate the OpenAPI documents and their examples.
- Obtain Backend 2 review.

### Tests

User terminal evidence confirms:

- Current OpenAPI structural validation passed.
- Created 16 current fictional JSON examples.
- Created 16 separate bilingual draft fictional JSON examples.
- Latest run passed 20 unittest test methods.
- Boundary coverage includes text and URL length limits, whitespace-only
  text, URL scheme/userinfo rejection, Unicode code points, result lists,
  extracted lists, duplicate extracted links and image OCR schema limits.
- Command: python -B -m unittest discover -s ai/tests -p "test_*.py" -v
- Coverage includes current and draft OpenAPI validity, route set,
  current response requirements, agent final states, source URL policies,
  error/status schema mappings and rejection checks, empty OCR fixture,
  bilingual language requirements and independent text length limits.

The initial example test run failed with ten reference-resolution errors
in the error-response test. Corrected local reference resolution in the
test helper. The subsequent current-contract run passed nine methods;
the latest combined run passed thirteen.

These are contract/schema tests. No running AI service, Backend integration,
provider calls, OCR processing, PII processing or model measurements have
been verified. Fixture confidence values have no evaluation meaning.


### Evidence

- User terminal output confirms a clean clone of Ali-Ahmed-Farag/Rasid.
- Inspected main baseline commit 051acdc.
- User terminal output confirms the task branch was created.
- Inspected README, CODEOWNERS, AI DTOs, result validator, AI stub,
  AI gateway, health probe and relevant Backend Master Spec excerpts.
- Backend already contains an AI gateway and a development stub.
- Current contract created at ai/openapi.yaml with info.version 1.0.0.
- Current examples created at ai/stub-responses/.
- Separate measurement draft created at ai/drafts/1.1.0-draft/.
- Contract test modules created at ai/tests/.
- Direct validation dependencies recorded at ai/requirements-contract.txt.
- Backend review notes recorded at docs/data-science/contracts/DS-T-001_CONTRACT_REVIEW.md.


### Compatibility findings

- Backend accepts plain Arabic text and localized text objects.
- Backend stub currently returns bilingual summary and reasons.
- DS current 1.0.0 contract remains single-language.
- Bilingual output remains pending measurement and team approval.
- Backend stub requires a key for health and omits version.
- DS contract exempts health from authentication and includes version.
- Sending a key to an authentication-exempt health route remains compatible.
- Backend HTTP timeouts are 25s/80s.
- DS internal execution budgets are 20s/70s.
- Different HTTP and internal execution budgets do not themselves conflict.

### Blockers

No blocker prevents preparing the contract.
Backend review and residual decision resolution remain pending.
Do not modify Backend-owned implementations to resolve these findings.

### Git commits

- c2a80615477a810547fdf2d3c60c8837f589f43b: current and draft contracts, fictional fixtures, validation tests and review documentation.
- Task remains in progress. Backend review is pending.

## Remaining task records

DS-T-004 through DS-T-024 have no implementation, test or completion
evidence recorded.

Their original dependency, deliverable and acceptance fields are recorded
in the Original task acceptance records section below.
Consult the original plan for supplemental requirements and execution order.
Do not infer dependencies from task numbering.

Each task record must include dependencies, status, deliverables,
acceptance criteria, tests, evidence, blockers and Git commits.

## Decision constraints

- Preserve all approved decisions and pending statuses.
- Treat B1 decisions as provisional pending X-12.
- Keep bilingual changes pending measurement and team approval.
- Keep H-06 proposed pending approval.
- Preserve H-05 security requirements and its recorded decision status.
- Preserve H-07 approval requirements for evaluation publication.
- Do not select unapproved providers or models.
- Use GitHub Codespaces for Docker-based work.
- Never commit secrets or real scan content.

## Completion accounting

Completed tasks: 1 of 24.
No runtime, integration, model evaluation or performance results verified.

## Boundary validation update

User terminal output confirms 20 passing test methods.
The earlier 13-method combined run is historical evidence.
No runtime, integration, latency or model measurements are claimed.

Boundary implementation is recorded under the Git commit subject
`test(ds): cover contract input and Unicode boundaries`.
Use Git history for its resulting hash.

Backend review remains pending. DS-T-001 remains in progress.

## DS-T-002

### Dependencies and status

In progress on feat/ds-t-002-service-skeleton, based on the unmerged
DS-T-001 branch. Contract review remains pending.

### Deliverables

- FastAPI service scaffold, configuration and health.
- Read-only shared embedding configuration.
- Refuse startup when actual vector dimensions mismatch vectorSize.
- Dockerfile and runnable service.
- ai/scripts/fetch_models and asset license documentation.
- Pinned offline embedding assets mounted read-only.
- OCR asset work waits for OQ-09 and license verification.

### Acceptance criteria

- Health returns status, version and activeModel.
- activeModel comes from the configured embedding modelSlug.
- Runtime documentation routes are disabled.
- Actual dimension mismatch prevents startup.
- Non-root container exposes port 8000 with a health check.
- Read-only runtime filesystem with writable temporary/cache mounts.
- Pinned assets load offline from a read-only model mount.
- No secrets in code.
- Preserve provisional decisions and cross-track ownership.

### Implemented

- Shared configuration reader validates modelSlug and vectorSize.
- Dimension comparison helper rejects incompatible dimensions.
- Application factory accepts an explicit runtime loader.
- Startup validates configuration and runtime-reported dimensions.
- Health exposes the configured modelSlug and last-known dependency state.
- Health does not make live provider calls.
- Documentation routes are disabled.
- Dependency availability state is supplied by the runtime loader.
- No real dependency monitors or model loader have been implemented.

OCR availability in health follows proposal PD-13 and is not represented
as an approved cross-track contract decision.

### Tests and evidence

User terminal output confirms 31 passing methods on Linux/Python 3.11.18,
including 20 contract methods, five configuration methods and six app methods.

The runtime loader and dependency states in app tests are fictional.
No actual model, Qdrant or OCR initialization has been verified.

Observed versions include FastAPI 0.168.1, Uvicorn 0.58.0,
Starlette 1.10.0, Pydantic 2.14.4 and HTTPX 0.29.0.
Starlette warns that its HTTPX TestClient integration is deprecated.

Direct and selected compatibility dependencies are pinned.
Resolved test-environment package versions were captured in
ai/requirements-test.lock.txt. The test Dockerfile now installs this file.
The lock captures versions without package hashes.

### Blockers and remaining work

- Obtain the agreed shared embedding configuration.
- Confirm embedding model selection, pinned revision and license status.
- Actual vector dimensions must come from initialized assets,
  not from copying the configured vectorSize.
- Implement runtime bootstrap and model loading.
- Implement Dockerfile, health check and read-only container tests.
- Implement env configuration for the established service variables.
- Implement fetch_models and offline asset verification.
- Keep layout/Compose decisions pending and preserve Backend 2 ownership.

### Git commits

Implementation checkpoint is recorded under the Git commit subject
`feat(ds): add tested service factory and embedding config scaffold`.
Resolve its hash using Git history.

DS-T-002 remains in progress. The production entrypoint, real model loading,
runtime environment wiring, runtime Dockerfile and X-Request-Id propagation
remain unimplemented. Environment parsing is implemented separately.

## DS-T-002 container test evidence

User terminal output confirms:

- ai/Dockerfile.test built successfully.
- All 31 methods passed inside the test image.
- Tests ran with networking disabled.
- Tests ran with a read-only root filesystem and a writable /tmp tmpfs.
- Container UID was verified as 10001.
- All capabilities were dropped during the test run.
- A test-environment dependency version lock was generated.

These results validate the test container. They do not establish a runnable
production AI service, offline model loading or a runtime health check.
The Starlette HTTPX deprecation warning remains recorded.
A pip cache warning during package inventory did not fail that command.

## Locked container verification

User terminal evidence confirms rebuilding ai/Dockerfile.test from
ai/requirements-test.lock.txt succeeded and all 31 methods passed
with networking disabled and a read-only root filesystem.

## DS-T-002 environment settings evidence

User terminal output confirms 36 passing test methods in the test container.

Implemented:
- Environment parser for established service variables.
- Provisional defaults of 6000 tokens and at most one provider retry.
- No automatic provider or model selection.
- Redacted settings representation and value-free validation errors.
- Empty ai/.env.example containing variable names only.
- Five settings test methods using fictional values.

The parser is not yet wired into a production entrypoint.
External provider configuration remains subject to existing decisions.
No real credentials were used in the tests.

This change is recorded under the Git commit subject
`feat(ds): add environment settings and redaction tests`.
Resolve its resulting hash using Git history.

## DS-T-003

### Dependencies and status

In progress, based on the unmerged DS-T-002 branch.
The application factory exists. Production runtime wiring remains incomplete.

### Deliverables

Content-free logging policy, tests and health/metrics baseline.
No new monitoring stack.

### Acceptance criteria

- Tests demonstrate exclusion of content, PII and keys from logs.
- Every request log carries traceId.
- Accept the Backend attempt GUID or generate one when absent.
- Echo X-Request-Id and use the same identifier in error traceId.
- Preserve pending alert and monitoring decisions.

### Implemented

- Allowlisted request metadata formatter.
- Raw log messages, arguments, exceptions and arbitrary extra fields excluded.
- Raw paths and query strings excluded from formatted metadata.
- ASGI request observability middleware with an explicit ID resolver dependency.
- Request state and response header propagation.
- Request latency logging without reading request bodies.
- Four HTTP middleware tests and five formatter tests.

### Tests and evidence

User terminal output confirms 45 passing test methods in the test container.
This includes the previous 36 methods plus nine observability methods.

HTTP tests use a fictional application and a test-only resolver for valid
and absent request IDs. Invalid-header behavior remains TBD.
The middleware has not yet been attached to the service application factory.

### Blockers and remaining work

- Resolve invalid X-Request-Id handling through contract review.
- Complete production startup wiring; application-factory integration is tested.
- Test live Uvicorn output; logging configuration has isolated subprocess tests.
- Verify error handling in the eventual production runtime.
- Retain unexpected-exception and concurrent request isolation regression tests.
- Add aggregate counters within the documented proposed metrics scope.
- Record patternsVersion at startup once the shared PII contract is available.
- Preserve OQ-33 alert decisions as pending.

### Git commits

Implementation checkpoint is recorded under the Git commit subject
`feat(ds): add content-free logging and request tracing middleware`.
Resolve its hash using Git history.

## DS-T-003 integration and logging configuration evidence

Latest user terminal output confirms 54 passing test methods.

Additional verified implementation:
- Optional observability integration in the service application factory.
- Health response contract preserved with request-ID propagation.
- Twelve concurrent test requests retain distinct supplied IDs.
- All ten established service error codes map to their HTTP statuses.
- Controlled error bodies, response headers and request logs share traceId.
- Unexpected exception content is excluded from response and captured request log.
- Logging configuration discards Uvicorn access messages.
- Server, root and configured HTTP client logging uses metadata formatting.
- Three isolated subprocess logging configuration tests passed.
- Logging policy documented in docs/data-science/security/LOGGING_POLICY.md.

Earlier test counts in this file are historical evidence.
No live Uvicorn process or production bootstrap has been verified.
Direct stdout/stderr writes and Python warnings are outside this formatter.
Invalid-header handling, aggregate counters and patternsVersion remain pending.

### Pull requests

- DS-T-001: https://github.com/Ali-Ahmed-Farag/Rasid/pull/57
- DS-T-002: https://github.com/Ali-Ahmed-Farag/Rasid/pull/58
- DS-T-003: https://github.com/Ali-Ahmed-Farag/Rasid/pull/59

All three were verified Ready for review. No approval or merge is claimed.

This checkpoint is recorded under the Git commit subject
`feat(ds): integrate tracing, error envelopes and server logging policy`.
Resolve the resulting hash through Git history.

## DS-T-003 live server and aggregate counter evidence

Latest user terminal output confirms 58 passing test methods.

The live Uvicorn test uses fictional runtime assets and verifies:
- Health response over loopback HTTP.
- Supplied request IDs in response headers.
- Unexpected error response with the same traceId.
- Request IDs present in captured operational logs.
- Body, query, key and exception sentinels absent from captured stdout/stderr.

The proposed process-local counters verify:
- Request count and accumulated latency by established endpoint.
- Independent snapshot copies.
- Unknown labels and invalid latency excluded.
- One thousand concurrent counter updates without lost increments.
- HTTP middleware integration under concurrent requests.

These counters do not produce percentile or model performance measurements.
No metrics endpoint or monitoring stack was introduced.

Remaining DS-T-003 work includes production bootstrap wiring,
agent/provider counters and patternsVersion.
The latter integrations depend on their owning components and shared contracts.
DS-T-003 remains in progress.

This checkpoint is recorded under the Git commit subject
`test(ds): verify live server logging and aggregate request counters`.
Resolve the resulting hash through Git history.

Detailed original records for all 24 tasks still require transcription from
the attached implementation plan. No task is complete merely because it has
a register row or a Pull Request.

## Original task acceptance records

These records transcribe the dependencies, deliverables, acceptance criteria
and blocking-decision fields from the original implementation-plan tables.
They supplement the evidence above and do not replace the original plan.
Supplemental B1 requirements, integration contracts and team decision statuses
remain applicable. No dependency is waived by this transcription.
Numbering below is for lookup; execution follows the original suggested order.
A listed decision is a source-plan dependency, not proof of a new active blocker.

### DS-T-001 acceptance record

- Status: Complete
- Original dependencies: none to start. Review Backend 2
- Original deliverable: [B1: REQ-DS-21] Final current `openapi.yaml`, stubs, residual TBD table and Backend 2 review. [B1: BD-02] Separate 1.1.0-draft OpenAPI and stub for measurement only.
- Original acceptance criteria: each endpoint/field/enum/established error documented. `ocrText` correct. No field invented. `TBD` declared. Backend 2 can build stub.
- Original blocking decisions: OQ-07, OQ-08 closed by a B1 decision (initial, awaiting X-12) [B1: BD-20] X-Service-Key, [B1: BD-12] 20s/70s.
- Tests: Relevant tests are included in the latest combined 58-method run. See earlier scoped evidence; no task completion is inferred.
- Evidence: Current and draft contracts, fictional fixtures and contract tests. See the DS-T-001 evidence and contract review document. Backend review completed and accepted.
- Current blockers: See current scoped evidence above; preserve the original decision statuses.
- Git commits: `c2a80615477a810547fdf2d3c60c8837f589f43b`, `0581d2266fc37df31a5717354aaffa973c7a0d20`, `aab5cc8c5097cda083ade51a5407ddc24afda53a`

### DS-T-002 acceptance record

- Status: In progress
- Original dependencies: DS-T-001 (contract)
- Original deliverable: locally runnable service + Dockerfile + health contract [B1: BD-88] ai/scripts/fetch_models and license documentation.
- Original acceptance criteria: Health returns `{status,version,activeModel}`. vectorSize mismatch refuses startup. No secrets in code. Dockerfile runs locally. [B1: REQ-DS-32] Confirm pinned assets load offline from a read-only mount.
- Original blocking decisions: AGR-4/9 (layout/Compose). OQ-21/32/33 — local work can start. OQ-32 resolved initially, OQ-33 alerts pending (§6).
- Tests: Relevant tests are included in the latest combined 58-method run. See earlier scoped evidence; no task completion is inferred.
- Evidence: Configuration reader, app factory, health, settings and test container. See DS-T-002 evidence above. Real model assets and production startup remain unverified.
- Current blockers: See current scoped evidence above; preserve the original decision statuses.
- Git commits: `07b02bdbb032e58299031e7ff5ec00b9aa9d84f7`, `0d9dbf3e1d678192bfe0f4f15478d84618ea28d9`

### DS-T-003 acceptance record

- Status: In progress
- Original dependencies: DS-T-002
- Original deliverable: logging policy + tests + health/metrics baseline
- Original acceptance criteria: test proves absence of text/PII/key. every request log carries `traceId`. No new monitoring stack.
- Original blocking decisions: OQ-33 (health degraded semantics) — logging baseline can start Provider/Qdrant definition settled initially, alerts pending (§6).
- Tests: Relevant tests are included in the latest combined 58-method run. See earlier scoped evidence; no task completion is inferred.
- Evidence: Logging, tracing, error envelopes, live test server and proposed counters. See DS-T-003 evidence above. Production wiring, agent/provider integration and patternsVersion remain pending.
- Current blockers: See current scoped evidence above; preserve the original decision statuses.
- Git commits: `1b71b2d26b3f114085852785327ff26f32d25222`, `ff6e2a64b4bae09ae2ebf4c209d9c0f490f04e4e`, `3b404007e3cb50e2d6c2d24623ec1110302e48d2`

### DS-T-004 historical acceptance record

- Status: In progress
- Original dependencies: DS-T-002. patterns from DE
- Original deliverable: scrub module + tests + `pii_scrub_failed` path
- Original acceptance criteria: No call to LLM/embeddings externally before scrub. failure → `pii_scrub_failed`. No mapping/logs. DE test cases pass. parity with .NET documented.
- Original blocking decisions: OQ-06. H-01 activate
- Tests: Windows/Python 3.11.8 passed six gate tests, then all nine gate and HTTP integration tests. The full suite before adding the three HTTP tests ran 88 methods: 87 passed and one POSIX-only test was skipped. pip check passed. No new Linux run is claimed.
- Evidence: Added pii_gate.py and nine focused tests. Missing scrubbers, exceptions and non-string outputs stop processing. HTTP fixtures verify 422 pii_scrub_failed, matching response/log trace IDs and exclusion of fictional private sentinels. Production analysis routes are not yet wired to this gate. The gate does not implement detection, normalization or DE rules.
- Current blockers: DE patterns.json, cases.json and the Python reference implementation are absent from this repository. Backend Master Spec v1.2.2 sections 3.9 and 12.1 document the schema, ordered normalization, overlap handling and zero-length failure behavior (BD-90..93). C-DE-01..07 remain B1_PROPOSED_PENDING_TEAM_REVIEW. Integration must use the delivered DE artifacts and preserve that approval status. Shared-rule execution, production wiring and literal Python/.NET parity remain unverified.
- Git commits: `d8aa394760027c4b2c122b80ac44d0826d775525`: fail-closed PII gate and nine focused tests.
- Pull request: https://github.com/Ali-Ahmed-Farag/Rasid/pull/61
- Review scope: Gate behavior and HTTP error integration only. Shared DE rules, production wiring and .NET parity remain outstanding.

### DS-T-005 acceptance record

- Status: Complete (v1 technical)
- Original dependencies: DS-T-002
- Original deliverable: safe fetcher + fixtures + security tests
- Original acceptance criteria: All H-05 fixtures pass. No internal connection/metadata. No public proxy. No complete URL in logs. Test evidence ready.
- Original blocking decisions: H-05 acceptance evidence (TD-SP-02) — implementation can begin
- Tests: Latest locked Linux runner passed 398 methods without failures, errors or skips, including ten new rejection-classification methods. Three failure-detection checks and pip check passed.
- Evidence: components/fetcher/FETCH_REJECTIONS.md and the dated classification record below supplement the existing fetcher and link-agent evidence.
- Remaining operational follow-ups: H-05, TD-SP-02, operational policy acceptance, target-environment DNS and outbound restrictions, proxy/egress verification, redirect and destination revalidation, resource and timeout measurements, and applicable privacy decisions. No remaining scoped v1 technical blocker.
- Git commits: Implementation checkpoint is recorded under `feat(ds): implement bounded URL fetching with H-05 controls`. Resolve its hash from Git history.

### DS-T-006 acceptance record

- Status: Complete (v1 technical)
- Original dependencies: DS-T-001
- Original deliverable: schema validator + sources builder + tests
- Original acceptance criteria: every source complies. No unretrieved source. Each enum valid. `agents` complete. schema tests pass.
- Original blocking decisions: OQ-10/11/34 — closed by a B1 decision (initial, awaiting X-12) (see §6)
- Tests: Latest locked Linux runner passed 372 methods with zero failures, errors or skips, including 15 retrieval/source linkage methods. Three failure-detection checks and pip check passed.
- Evidence: components/retrieval/RETRIEVAL_SOURCES.md and the dated linkage record below supplement earlier retrieval and assembly evidence.
- Remaining follow-ups: B1/X-12, source provenance, licensing, attribution and display permission, real DE cleaning, real Retrieval/Agent integration, semantic evidence support and production integration. C-DE-14 and CHG-11 technical compatibility confirmed. No remaining scoped v1 technical blocker.
- Git commits: The final-agent correction is recorded under `fix(ds): enforce exact final agent fields`. Resolve its resulting hash from Git history.

### DS-T-007 acceptance record

- Status: Complete (v1 technical)
- Original dependencies: DS-T-002. DE config/alias/payload
- Original deliverable: retriever + payload validator + mock Qdrant tests
- Original acceptance criteria: read only. alias only. vectorSize mismatch refuses startup. payload required fields validated. No writes.
- Original blocking decisions: OQ-13/15/18. AGR-1/8
- Historical tests: Locked Linux runner passed 372 methods with zero failures, errors or skips, including 15 retrieval/source linkage methods. Three failure-detection checks and pip check passed.
- Evidence: components/retrieval/RETRIEVAL_SOURCES.md and the dated linkage record below supplement earlier retrieval and assembly evidence.
- Historical blockers at initial review: DE embeddings config/schema/fixtures/alias, real model assets, protocol/search decisions and actual adapter/startup integration. Preserve OQ-13/15/18 and AGR-1/8 statuses.
- Git commits: Implementation checkpoint is recorded under `feat(ds): add alias-bound read-only retrieval components`. Resolve its hash from Git history.

- Backend and Data Engineering: APPROVED for v1 technical closure.
- C-DE-14 compatibility and claims_current confirmed.
- Current verification: 46/46 schema checks, 124 focused passes,
  13 ONNX-dependent skips.
- Remaining integration obligations are tracked separately.

### DS-T-008 acceptance record

- Status: Complete (v1 technical)
- Original dependencies: DS-T-002/004
- Original deliverable: adapter + stub provider + error mapping tests
- Original acceptance criteria: No call before scrub. No identity or account data. Map timeouts and unavailability to `ai_timeout`/`ai_unavailable` and follow IC-03 for throttling and invalid output. No key in logs. retries within limit.
- Original blocking decisions: OQ-01/25/30/TD-SP-03. H-01
- Historical tests: Locked Linux runner passed 357 tests with zero failures, errors or skips. Six new service-error methods exercise HTTP propagation and optional-feed isolation. Three failure-detection checks and pip check passed.
- Evidence: components/agents/AGENT_ERROR_HANDLING.md and the dated shared service-error record below supplement this task's earlier component evidence.
- Historical blockers at initial review: Provider/model/privacy approval, real DE scrub rules, tokenizer/usage verification, provider construction and orchestrator integration. Preserve OQ-01/25/30 and TD-SP-03 statuses.
- Git commits: Implementation checkpoint is recorded under `feat(ds): add gated LLM calls, token accounting and bounded retries`. Resolve its hash from Git history.
- Technical closure: Backend approved; see closure-reports/DS-T-008_ACCEPTANCE_REVIEW.md.

### DS-T-009 acceptance record

- Status: Complete (v1 technical)
- Original dependencies: DS-T-004/006/008
- Original deliverable: agent + prompt v1 + schema tests
- Original acceptance criteria: schema-valid. Each claim/link from text. No PII to LLM. isolated failure. No logs.
- Original blocking decisions: OQ-10/11 — closed by a B1 decision (initial, awaiting X-12) (see §6)
- Historical tests: Locked Linux runner passed 388 methods without failures, errors or skips. Three new prompt-version methods verify both hashes, historical-file rejection and actual client/counter input. Three failure-detection checks and pip check passed.
- Evidence: components/llm/PROMPT_REGISTRY.md, components/agents/MESSAGE_ANALYZER.md and the dated v2 alignment record below supplement earlier component evidence.
- Historical blockers at initial review: Real DE phone/scrub rules and parity, production wiring, provider/prompt evaluation and orchestrator-level dependency and failure decisions remain outstanding.
- Git commits: The local-link correction is recorded under `fix(ds): keep message URLs out of provider input`. Resolve its resulting hash from Git history.
- Technical closure: Backend approved; see closure-reports/DS-T-009_ACCEPTANCE_REVIEW.md.

### DS-T-010 acceptance record

- Status: Complete (v1 technical)
- Original dependencies: DS-T-005/008
- Original deliverable: agent + H-05 integration tests + feed stub
- Original acceptance criteria: H-05 tests pass. No internal connection. No content/identity to provider. isolated failure. agent status correct.
- Original blocking decisions: OQ-14/31 — OQ-14 open, OQ-31 closed by a B1 decision (initial, awaiting X-12) [B1: BD-29] 3 links
- Historical tests: Latest locked Linux runner passed 398 methods without failures, errors or skips, including ten new rejection-classification methods. Three failure-detection checks and pip check passed.
- Evidence: components/fetcher/FETCH_REJECTIONS.md and the dated classification record below supplement the existing fetcher and link-agent evidence.
- Historical blockers at initial review: Real feed integration and source provenance, minimum-indicator privacy policy, approved destination-block label semantics, production wiring, deployment network evidence and operational measurements remain.
- Git commits: The isolation correction is recorded under `fix(ds): isolate optional link failures within agent deadline`. Resolve its resulting hash from Git history.
- Current technical acceptance: closure-reports/DS-T-010_ACCEPTANCE_REVIEW.md.

### DS-T-011 acceptance record

- Status: Complete (v1 technical)
- Original dependencies: DS-T-007/008
- Original deliverable: agent + retrieval tests + provider stub
- Original acceptance criteria: each citation from retrieved evidence. Send only scrubbed claims. isolated failure. Never invent evidence.
- Original blocking decisions: OQ-14
- Historical tests: Latest locked Codespaces Docker runner passed 487 tests in 13.760 seconds without failures, errors or skips. Three offline failure-detection checks passed. Eight new methods cover explicit ranking and source-approval integration.
- Evidence: components/agents/FACT_RESEARCHER.md records RAG/Fact Check branch integration, scrubbed evidence handoff and explicit caller-score ranking. Integration tests preserve candidate/source positions and demonstrate that ranking cannot bypass source approval.
- Historical blockers at initial review: The ranking mechanism exists, but a real scoring model, calibrated selection thresholds and semantic support evaluation remain unprovided. Concrete provider client/decoder, verified provenance/license policy and privacy approval remain pending OQ-14/X-02. DE artifacts, PII parity and runtime/orchestrator/writer integration remain outstanding.
- Git commits: Scaffold: 26f2776442eb0b6d81ff74a1367835e3c085674c (PR #81). Inspection/handoff: 81839e428023151b255d1a1a6a4923e230353b57 (PR #82). Fact Check integration checkpoint is pending commit.
- Current technical acceptance: closure-reports/DS-T-011_ACCEPTANCE_REVIEW.md.

### DS-T-012 acceptance record

- Status: Complete (v1 technical)
- Original dependencies: DS-T-009/010/011
- Original deliverable: agent + policy module + schema/citation tests
- Original acceptance criteria: `category=null` only with Unsure. confidence 0..1. Each reason/supported source. Never invent evidence. Unsure Completed.
- Original blocking decisions: OQ-12/13/19
- Historical tests: Locked Codespaces Docker runner passed 516 tests in 15.386 seconds without failures, errors or skips. Three offline failure-detection checks passed. This checkpoint adds 29 methods.
- Evidence: components/agents/VERDICT_WRITER.md documents strict internal output parsing, request-bound evidence snapshots, citation resolution, explicit support/sufficiency policy assessment and existing-contract assembly.
- Historical blockers at initial review: Writer provider invocation, registered draft prompt and explicit insufficient-evidence abstention flow remain unimplemented. Real support/sufficiency policy, confidence semantics and writer-failure behavior remain pending OQ-12/13/19. DE rules/parity, provider approval, Egyptian Arabic/PII output evaluation and actual orchestrator/Backend Completed integration remain outstanding.
- Git commits: Implementation is on feat/ds-t-012-verdict-output; output-validation checkpoint is pending commit.
- Current technical acceptance: closure-reports/DS-T-012_ACCEPTANCE_REVIEW.md.

### DS-T-013 acceptance record

- Status: Complete (v1 technical)
- Original dependencies: DS-T-009..012
- Original deliverable: orchestrator + failure-path tests
- Original acceptance criteria: agent failure does not halt path. No persistent state. `agents` reflects statuses. Each path has a test.
- Original blocking decisions: PD-02/03
- Historical tests: Locked Codespaces Docker runner passed 611 tests in 19.792 seconds without failures, errors or skips. This adds 58 methods. Three failure-detection checks and all 40 shared PII v1.0.0 cases passed.
- Evidence: architecture/ORCHESTRATOR.md records sequential agent coordination, text/link/image paths, short-OCR bypass and offline component integration.
- Historical blockers at initial review: PD-02/03 details, Threat Feed evidence conversion, production adapters and routes, real OCR/H-06, semantic policies and Backend integration remain outstanding. OQ-19 and OQ-30 remain unresolved.
- Git commits: Implementation is on feat/ds-t-013-orchestrator; commit not yet recorded.
- Current technical acceptance: closure-reports/DS-T-013_ACCEPTANCE_REVIEW.md.

### DS-T-014 acceptance record — Historical

- Status: In progress
- Original dependencies: DS-T-002/003. H-06 values
- Original deliverable: OCR module + benchmark + H-06 tests
- Original acceptance criteria: no stored image. limits enforced. `ocrText` passes for scrub. No text logging. benchmark documented.
- Original blocking decisions: OQ-03/09/41. H-06 OQ-41 resolved initially, engine and limits pending (§6).
- Tests: Locked Docker CI passed 640 regression tests and 10 real OCR integration tests. This adds 39 test methods. All three failure-detection checks and 56 shared PII v1.1.0 cases passed. CI exit code: 0.
- Evidence: components/ocr/LOCAL_OCR.md, benchmarks/OCR_BENCHMARK.md, security/OCR_LICENSE_REVIEW.md and security/OCR_PII_FINDINGS.md. Benchmark completed 48 synthetic executions with 36 exact matches.
- Current blockers: Final engine and limits approval, representative Arabic and mixed-language accuracy evaluation, PII normalization gaps, production resource configuration, cleanup hardening, HTTP/Backend integration and final H-01/H-06 acceptance.
- Git commits: Implementation is on feat/ds-t-014-local-ocr; commit not yet recorded.

### DS-T-015 acceptance record

- Status: Not started
- Original dependencies: DE datasets/manifests/labels
- Original deliverable: baseline files + version + metrics
- Original acceptance criteria: reproducible. versioned. No test leakage. class weights. No use in verdict production before TD-DS-02.
- Original blocking decisions: AGR-8. TD-DS-02/OQ-43
- Tests: Not run for this task. No acceptance evidence recorded.
- Evidence: No implementation evidence recorded.
- Current blockers: Not yet assessed for execution. Original dependencies remain recorded above.
- Git commits: None recorded for this task.

### DS-T-016 acceptance record

- Status: Not started
- Original dependencies: DE config/pairs. AGR-1
- Original deliverable: retrieval measurements + recommendation to DE
- Original acceptance criteria: same config/index. sample 100 expand 200 at difference of <10 points. results tied to version. No change alias from DS.
- Original blocking decisions: AGR-1/8. OQ-13
- Tests: Not run for this task. No acceptance evidence recorded.
- Evidence: No implementation evidence recorded.
- Current blockers: Not yet assessed for execution. Original dependencies remain recorded above.
- Git commits: None recorded for this task.

### DS-T-017 acceptance record

- Status: Not started
- Original dependencies: DS-T-014/015/016. Test sets
- Original deliverable: harness + report JSON + version checks [B1: REQ-DS-26] Draft schema and one JSON report per test set.
- Original acceptance criteria: Each figure linked using testSetVersion. No leakage. Report schema-valid. Do not claim unapproved thresholds. [B1: REQ-DS-30] Verify offline pattern hit rates and local retrieval impact.
- Original blocking decisions: OQ-02/H-07. OQ-05/16/17/27/29
- Tests: Not run for this task. No acceptance evidence recorded.
- Evidence: No implementation evidence recorded.
- Current blockers: Not yet assessed for execution. Original dependencies remain recorded above.
- Git commits: None recorded for this task.

### DS-T-018 acceptance record

- Status: Not started
- Original dependencies: DS-T-017. Test sets
- Original deliverable: protocol + results + rubric
- Original acceptance criteria: documented sample. rubric approved. versioned results. No generated data.
- Original blocking decisions: OQ-28
- Tests: Not run for this task. No acceptance evidence recorded.
- Evidence: No implementation evidence recorded.
- Current blockers: Not yet assessed for execution. Original dependencies remain recorded above.
- Git commits: None recorded for this task.

### DS-T-019 acceptance record

- Status: Not started
- Original dependencies: DS-T-013. Backend 2. Compose
- Original deliverable: integration test suite + evidence
- Original acceptance criteria: each contract scenario passes. No hanging. correct errors. No content in logs.
- Original blocking decisions: OQ-04/H-02. OQ-07/08. OQ-40 Only OQ-04/H-02 remains open here (§6).
- Tests: Not run for this task. No acceptance evidence recorded.
- Evidence: No implementation evidence recorded.
- Current blockers: Not yet assessed for execution. Original dependencies remain recorded above.
- Git commits: None recorded for this task.

- Deferred from DS-T-003 by the Backend v1 agreement (2026-12-25): production monitoring verification and production dependency logging. Verify with real dependencies during DS-T-019 without introducing a new monitoring stack or changing the API contract.

### DS-T-020 acceptance record

- Status: In progress
- Original dependencies: DS-T-003..006
- Original deliverable: test files + CI instructions
- Original acceptance criteria: tests works in CI. fails on violation of H-01/H-05/schema. No secrets.
- Original blocking decisions: Backend 2 CI
- Tests: Codespaces locked Linux runner passed 329 tests with zero failures, errors or skips. Three offline failure-detection checks and pip check passed.
- Evidence: ai/scripts/run_ci_tests.sh, ai/scripts/verify_ci_failures.py, testing/CI_TESTS.md and the dated evidence below.
- Current blockers: Backend 2 must connect the supplied command to shared CI. Hosted execution and full acceptance coverage remain to be evidenced.
- Git commits: Implementation is recorded under `feat(ds): provide locked CI test runner and failure checks`. Resolve its resulting hash from Git history.

### DS-T-021 acceptance record

- Status: Not started
- Original dependencies: DS-T-004/005/014
- Original deliverable: review package + evidence + open risks
- Original acceptance criteria: each security requirement has evidence/gap. No claim of removing PII complete. disclosure ready.
- Original blocking decisions: OQ-01/26. H-06
- Tests: Not run for this task. No acceptance evidence recorded.
- Evidence: No implementation evidence recorded.
- Current blockers: Not yet assessed for execution. Original dependencies remain recorded above.
- Git commits: None recorded for this task.

### DS-T-022 acceptance record

- Status: Not started
- Original dependencies: all
- Original deliverable: runbook + release manifest + handoff note
- Original acceptance criteria: another team can operate independently. Each artifact is versioned. rollback documented. No secrets.
- Original blocking decisions: —
- Tests: Not run for this task. No acceptance evidence recorded.
- Evidence: No implementation evidence recorded.
- Current blockers: Not yet assessed for execution. Original dependencies remain recorded above.
- Git commits: None recorded for this task.

### DS-T-023 acceptance record

- Status: In progress
- Original dependencies: DS-T-001
- Original deliverable: registry + release manifest + tests
- Original acceptance criteria: No prompt unversioned. Each report includes components. hash fixed.
- Original blocking decisions: No
- Tests: Latest locked Linux runner passed 388 methods without failures, errors or skips. Three new prompt-version methods verify both hashes, historical-file rejection and actual client/counter input. Three failure-detection checks and pip check passed.
- Evidence: components/llm/PROMPT_REGISTRY.md, components/agents/MESSAGE_ANALYZER.md and the dated v2 alignment record below supplement earlier component evidence.
- Current blockers: Remaining DS work includes release-component linkage, report integration and release validation. Actual component identities depend on their owning tasks and approved artifacts.
- Git commits: Implementation is recorded under `feat(ds): verify versioned prompts against registry`. Resolve its resulting hash from Git history.

### DS-T-024 acceptance record

- Status: Not started
- Original dependencies: DS-T-015/016
- Original deliverable: issue template + cadence + examples
- Original acceptance criteria: each issue has owner/status. No direct changes by DS. Document response.
- Original blocking decisions: DE process. OQ-39 (escalation SLA)
- Tests: Not run for this task. No acceptance evidence recorded.
- Evidence: No implementation evidence recorded.
- Current blockers: Not yet assessed for execution. Original dependencies remain recorded above.
- Git commits: None recorded for this task.

## Task record transcription verification

All 24 original task IDs now have dependency, status, deliverable,
acceptance, decision, test, evidence, blocker and Git-commit fields.
No task status changed during transcription.
Completed tasks remain zero of 24.
Historical notes describing missing transcription are superseded by this section.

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

## PR #58 base synchronization

PR #57 was merged into main.
This branch is being synchronized with main to retain its contract corrections.
The progress conflict was resolved by retaining both sets of evidence.

Earlier descriptions of an unmerged DS-T-001 branch are historical.
DS-T-002 remains a partial implementation.
No pending B1, bilingual, model or layout decision is promoted by this merge.
The combined suite passed 41 unittest methods on Windows/Python 3.11.8.
pip check passed. This run includes the five PR #57 compatibility tests.
The Docker container was not rerun during this Windows verification.

## PR #58 review after synchronization

PR #58 now targets main.
Merge commit d5a2dee5770b1c491dbe5efe195407f1d115a842 preserves the
DS-T-002 implementation and reviewed DS-T-001 contract corrections.

The combined Windows suite passed 41 test methods and pip check passed.
The working tree was clean after pushing the synchronization commit.
GitHub reported no merge conflicts.

The submitted implementation is suitable for review as a partial scaffold.
DS-T-002 remains in progress. Real model assets, production bootstrap,
runtime Dockerfile and offline model verification remain outstanding.

GitHub CI results for the retargeted PR remain pending verification.

## PR #59 synchronization and review work

Both parent PRs were merged into main.
This synchronization retains all 24 task records and both parent corrections.
Earlier descriptions of unmerged parent branches are historical.

The live socket-inheritance test is POSIX-specific and is skipped on Windows.
It remains enabled in the Linux test container.
This platform annotation does not claim a new successful Linux run.

Framework error handling, tracing and independent error-status expectations
were corrected in the following checkpoint. DS-T-003 remains in progress.

## PR #59 pre-merge regression corrections

Implemented framework validation/HTTP error sanitization, independent
error-status expectations, default request tracing, context isolation,
invalid/duplicate-header handling and safe exception correlation metadata.

User terminal evidence confirms 82 methods on Windows/Python 3.11.8,
with 81 passing and one POSIX-only live-server test skipped.
The live-server test now checks server ERROR record correlation and errorCode.
Independent Linux/Python 3.12.16 verification of the staged archive passed
all 82 tests without skips, including the strengthened live-server test.
The locked environment also passed pip check.

Contract documents now describe invalid/repeated request-ID errors and
health error responses. Bilingual output remains inactive.
DS-T-003 remains in progress. No production readiness is claimed.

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

## 2026-12-19 DS-T-023 prompt registry evidence

The tested working tree is based on
6f2c3cea118dc61061250d6d22542cbd07e726ac.
It contains the registry, verifier, message-loader integration and
twelve new tests. Documentation was updated after the successful run.

Codespaces Linux container evidence records 329 tests in 7.022 seconds.
All passed with zero failures, errors or skips.
The six focused registered-loader tests also passed.
The full suite includes six registry tests and the POSIX live-server test.
pip check and git diff --check passed.

The image was built using ai/Dockerfile.test and
ai/requirements-test.lock.txt, with dependency-layer cache reuse.
Tests used --network none with local loopback available.

- Image tag rasid-ai-test:ds-t-023-registry
- Docker image inspect .Id
  sha256:ffc32355e093574684c31da9cc7c959433963d8f9125693a5e0ba594caa4c2d4
- Dependency-lock SHA-256 4a00212a6ea6559fb77db2b662b6232d8fad43e062357a04fd69ebb115737485

An earlier host-Python focused loader run could not import FastAPI.
The same tests subsequently passed inside the locked container.
No host-package installation was required.

### Acceptance checkpoint

| Field | Evidence or remaining work |
|---|---|
| Implemented scope | Local prompt version/hash inventory and verification during message-prompt file loading |
| Versioned artifact | message-analyzer-v1 remains a draft for offline testing |
| Drift detection | Tests reject changed text, missing final newline, missing registry, wrong version and unregistered files |
| Platform handling | Strict UTF-8 text with CRLF/CR normalized to LF before hashing |
| Remaining DS work | Link release components, validate release completeness and integrate versions into evaluation reports |
| External dependencies | Actual LLM, baseline, embedding, dataset and test-set identities from approved choices and their owning implementation tasks |
| Task status | In progress |
| Complete condition | Original DS-T-023 registry, release manifest and report-component acceptance criteria have evidence |
| Later runtime integration | DS-T-002/013 must use verified loading when constructing the actual service pipeline |

See components/llm/PROMPT_REGISTRY.md for usage and limitations.
The dated PR #69 checkpoint remains historical evidence of the state
before DS-T-023 started. DS-T-011 remains Not started.

## 2026-12-19 DS-T-020 CI contribution evidence

The tested implementation working tree is based on
871691766c47da2b369e495242730a8ccb9d0e65.

Command bash ai/scripts/run_ci_tests.sh completed successfully in
GitHub Codespaces. Container Python was 3.11.18.
The locked dependency check passed.

The full Linux suite passed 329 tests in 6.960 seconds.
There were zero failures, errors or skips.
Three additional failure-detection checks passed.

For each selected regression test, the script verifies a passing baseline,
exactly one expected assertion failure with a deliberately invalid test
double, and a passing restored test. Import errors, skips and unexpected
result counts fail the check. Patches are scoped to the check process.

These demonstrate sensitivity of the selected fail-closed, address-policy
and response-validation assertions. They do not establish DE pattern
quality, .NET parity or production network restrictions.

The image identifier printed by docker build --quiet was
sha256:1ef4011363aa74db9b9a379a9be31b887642b7f949511731d0fbf23fe49c26f3.

The test image uses ai/requirements-test.lock.txt.
Test execution uses --network none, with loopback available.
The build may use Docker cache and requires dependency/base-image access.

Only AI-owned scripts, its test Dockerfile and DS documentation are changed.
The shared workflow has not been modified.
Backend 2 integration instructions are in testing/CI_TESTS.md.

DS-T-020 remains In progress. Complete requires hosted CI execution and
evidence for the original acceptance criteria. Tests for capabilities
awaiting implementation must be added by their owning tasks.
DS-T-011 remains Not started.

## 2026-12-19 DS-T-009 local-link privacy correction

### Change and observed behavior

The analyzer collects up to five unique normalized HTTP(S) links from
the original message without network access.
Paths and queries remain available in the internal result.
Credentials and fragments are removed by existing normalization.

After the supplied scrubber succeeds and the local phone-literal checks
pass, every recognized URL token is removed from the provider-visible
text. Removal covers links beyond the output limit.
The counter receives the same rendered prompt sent to the wrapped client.
Retry attempts repeat this separation.

The model output retains its existing claims/links/entities JSON shape.
Because the provider-visible text has no recognized URL tokens, nonempty
model-generated links fail source-membership validation.
Result links come from local extraction, including on ordinary
provider/output failure.

### Verified Linux evidence

The tested implementation working tree is based on
8a30c0093bb61ec8fff39edfe46a1e7722de0d3c.

Command bash ai/scripts/run_ci_tests.sh completed in Codespaces.
Container Python was 3.11.18.
The full suite passed 344 tests in 7.363 seconds, with zero failures,
errors or skips. This includes 15 new local-link/privacy methods.

Tests inspect the actual client and token-counter arguments, retained
local links, URL removal beyond five links, retries, model link rejection
and zero counter/provider calls when scrubbing fails.

All three existing failure-detection checks passed.
pip check and git diff --check passed.
Tests ran with external networking disabled and loopback available.

The image identifier printed by the runner was
sha256:4612982030210b637b062f1f1ed3c00079d83a815eac77732105db4fcdb272bd.

Documentation changes were made after the successful implementation run.
Earlier test totals above remain historical evidence.

### Remaining acceptance

DS-T-009 remains In progress.
This correction uses the existing conservative HTTP(S) token rule.
It does not establish complete URL detection, real PII removal,
normalization parity or semantic claim grounding.

DE-owned phone/scrub rules and shared cases remain required.
Service-error propagation, production wiring and provider/prompt
evaluation remain outstanding DS work or dependencies.

Local links must pass H-05 before fetching. Downstream components must
preserve the separation between local URL data and external model text.
No prompt version, public API field or OpenAPI document changes here.
The existing prompt remains a draft.

Complete requires the original DS-T-009 acceptance criteria and evidence,
including its applicable cleaning, failure and integration requirements.
DS-T-011 remains Not started.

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
real cleaning integration, the generic UserReports title and upstream
explanation handling remain outstanding.

Empty-OCR routing remains with DS-T-013/014.
The assembler does not establish source provenance or PII safety.

Complete requires the original DS-T-006 acceptance criteria and evidence
for its remaining source and integration obligations.
DS-T-011 remains Not started.

## 2026-12-19 shared agent service-error correction

The tested implementation working tree is based on
872f5d20dca8ac34b3cb6e255fd3e1f2f1593cf8.

Message analysis now propagates rate_limited with validated Retry-After.
It no longer reduces that exception to a Failed result without guidance.

InvalidModelOutput identifies unusable model replies and structured
extractions internally. Its public code remains internal_error.
The message agent propagates this type instead of silently isolating it.
The existing ten public error codes and OpenAPI documents are unchanged.

Ordinary optional-feed failure remains isolated.
The existing conservative propagation of optional-feed 429 is preserved.
No exception to that policy or concurrent error precedence is approved here.

Command bash ai/scripts/run_ci_tests.sh passed in Codespaces.
Container Python was 3.11.18.
All 357 tests passed in 8.556 seconds, without failures, errors or skips.
Six new methods exercise real agent calls through fixture HTTP routes
and direct optional-feed integration.

Coverage includes valid, missing and invalid Retry-After values,
trace correlation in response/header/log, sanitized messages,
no 429 or malformed-output retry, token charges and scrub-failure cutoff.
A malformed optional-feed result remains an isolated agent failure.

The three existing failure-detection checks passed.
pip check and git diff --check passed.
Test containers used external networking disabled with loopback available.

The image identifier printed by the runner was
sha256:69fda3fade940a6d63a8a54c5226e06ba3d6b459e2e71dc1e45fcf72de9942af.

Documentation was updated after the successful implementation run.
Earlier totals and behavior checkpoints remain historical evidence.

DS-T-008, DS-T-009 and DS-T-010 remain In progress.
Their provider/rule integration, evaluation and remaining original
acceptance obligations are not discharged by this correction.

DS-T-013 owns final service-response decisions when required dependencies
fail, shared deadlines, writer capacity and concurrent error handling.
TokenBudgetExceeded remains internal pending OQ-30.
Actual production analysis routes are not introduced by fixture tests.

The correction commit is recorded under
`fix(ds): preserve agent service errors and retry guidance`.
Resolve its resulting hash from Git history.
DS-T-011 remains Not started.

## 2026-12-19 retrieval-to-source linkage evidence

The tested implementation working tree is based on
9b5fc0e6f65d386ecbe381b229a8202baf25503f.

The helper scrubs the claim before local embedding and invokes the existing
prepared, alias-bound Retriever. Detached payload snapshots bind selections
to one retrieval operation.

Selected payloads require an explicit source approval check.
Only type/title/url reach the existing source builder and response assembler.
Model-proposed sources cannot replace the selected retrieved descriptors.
Missing or rejected approval fails the selected source operation.

Command bash ai/scripts/run_ci_tests.sh passed in Codespaces.
Container Python was 3.11.18.
All 372 tests passed in 9.479 seconds with no failures, errors or skips.
Fifteen new methods cover linkage, approval, cross-retrieval rejection,
snapshots, public fields, source rules, list limits and deadline behavior.
Scrub failure prevents embedding and adapter queries.
Cancellation and invalid-vector checks passed.

The three existing failure-detection checks passed.
pip check and git diff --check passed.
Test containers used external networking disabled with loopback available.

The image identifier printed by the runner was
sha256:9f23b87823cd67973faf0dbda9580598020213d40b7132222c6ea177df05ee02.

Documentation was updated after the successful implementation run.
The tests use fictional schemas, licenses, approval policies and adapters.
They establish no actual rights, DE approval, model identity or Qdrant
integration.

DS-T-006 and DS-T-007 remain In progress.
Actual DE contracts, governed-source approval, real model/adapter integration
and production wiring remain outstanding.
Explanation support after source trimming belongs to the owning
writer/orchestrator/evaluation tasks.

No public evidenceId, DE payload field, point-ID format, search default or
OpenAPI change is introduced. Pending C-2 decisions retain their owners.

Implementation is recorded under
`feat(ds): link retrieved evidence to approved response sources`.
Resolve its resulting hash from Git history.
DS-T-011 remains Not started.

## 2026-12-19 per-link failure isolation

### Implemented scope

Local fetch transport failures, typed fetch timeouts and fetch-policy
rejections are handled inside the selected-link loop.
Ordinary optional-feed errors are also isolated per selected link.
The remaining links are processed while the shared agent deadline permits.

A rejected fetch is not retried and does not trigger a feed lookup.
Valid sources from earlier and later links are retained.
At most the existing three selected links are considered.

Internal LinkFailure entries record zero-based selected position, stage,
established error code when applicable and policy_rejected.
They contain no URL, body or exception text and are not public API fields.

For local failures, error_code retains the first non-null diagnostic code.
The failures list preserves all recorded causes in selection order.
This is not a severity rule for concurrent service errors.
An agent-wide fatal timeout overrides the summary with ai_timeout.

Cancellation, rate_limited with safe retry guidance and pii_scrub_failed
stop processing. No extra attempt is added.
The final monotonic check also catches expired synchronous source-assembly
time before returning success. It does not preempt synchronous work.

### Verified evidence

The tested implementation working tree is based on
2787accda854aed26d5a35b65019d724a27804b4.

Command bash ai/scripts/run_ci_tests.sh completed in Codespaces.
The locked Linux suite passed 385 tests in 9.149 seconds.
There were zero failures, errors or skips.
Thirteen new methods cover first/middle/last local failures,
retained evidence, actual fetcher address validation with offline transport
substitutes, service cutoffs, cancellation and deadline behavior.

The private-address test confirms the actual fetcher does not invoke the
connection substitute for the blocked answer and proceeds to the third link.
All network-facing operations in these tests use offline substitutes.

The three existing failure-detection checks passed.
pip check and git diff --check passed.
Test containers used external networking disabled with loopback available.
Documentation was updated after the successful implementation run.
Earlier evidence totals remain historical checkpoints.

### Remaining acceptance and preserved decisions

DS-T-010 remains In progress.

When all recorded failures are fetch-policy rejections, the existing
caller-supplied unsafe_link_status still determines the overall label.
This includes a caller-supplied Skipped label even if other links yielded
sources. The failure metadata and retained evidence remain available.
No production default or final safety verdict is selected.

FetchPolicyError still covers multiple rejection reasons, including
destination and response-policy rejection. The legacy unsafe_blocked flag
does not establish maliciousness. More detailed rejection classification
and the shared unsafe-label decision remain outstanding.

Real feed integration, minimal indicator/privacy policy, genuine source
provenance, deployment egress evidence and operational measurements remain.
Cancellation of a resolver wait does not prove its worker thread stopped.
Production orchestration and concurrent error decisions retain their
existing owning tasks.

The correction commit is recorded under
`fix(ds): isolate optional link failures within agent deadline`.
No OpenAPI change is introduced.
DS-T-011 remains Not started.

## 2026-12-19 message prompt v2 local-link alignment

The loader selects draft message-analyzer-v2 for offline testing.
The existing claims/links/entities output shape is preserved.
The model must return an empty links list while local code owns link extraction.
Historical v1.txt is unchanged and remains in the registry.
The current loader rejects loading v1.txt as its selected prompt.

Canonical text hashes use strict UTF-8 and the existing LF normalization.

| Version | Canonical SHA-256 |
|---|---|
| message-analyzer-v1 | 32193997b3506ca818b6e6cc3453d3cf5da755fcbe0e3ef2eabfc4e976fa9bfd |
| message-analyzer-v2 | 04a0a1a5d68d58b50613af9f4e1018885be0a27c16be003203eac5e917df6f90 |

The tested implementation working tree is based on
e8776fd63444a31957262478af16ca8cc680ef02.

Command bash ai/scripts/run_ci_tests.sh passed in Codespaces.
All 388 locked Linux tests passed in 9.040 seconds without failures,
errors or skips. Three new methods verify both version hashes,
historical-file rejection and actual loaded-v2 client/counter inputs.

The same rendered prompt reached the client and counter.
The result retained the locally extracted fictional link.
URL path/query sentinels were absent from provider input.

The three existing failure-detection checks passed.
pip check, git diff --check and the unchanged-v1 diff check passed.
Test containers used external networking disabled with loopback available.
Documentation was updated after the successful implementation run.

DS-T-009 and DS-T-023 remain In progress.
Draft loader selection is not production approval or measured model quality.
Real DE rules and parity, provider integration, Arabic/Egyptian quality,
adversarial evaluation and production wiring remain outstanding.
DS-T-023 also requires release-component linkage and report integration.
PD-05 and existing pending decision statuses are preserved.

No public extraction shape or OpenAPI change is introduced.
DS-T-011 remains Not started.
Implementation is recorded under
`fix(ds): align draft message prompt with local link extraction`.
Resolve its resulting hash from Git history.

## 2026-12-20 fetch rejection classification

The tested implementation working tree is based on
986c96e7142ff05e06c6ffa28a68a40cd25f156d.

Internal FetchPolicyError subclasses now distinguish destination blocks,
unsupported URL forms and response-format/content/limit rejection.
Transport failures and timeouts retain their existing distinct types.

LinkFailure now records rejection_kind as internal metadata.
unsafe_blocked is set only for destination blocks.
The caller-supplied unsafe_link_status applies only when all failures
are destination blocks. Response, URL and generic policy rejection produce
Failed even when that caller label is Skipped.

The existing generic exception messages remain fixed and content-free.
Consumers must use exception types and metadata rather than infer meaning
from the legacy message string.

Fetch limits, address restrictions, peer checks, redirect revalidation,
connection cleanup and per-link failure isolation are preserved.
No new public error code or OpenAPI field is introduced.

Command bash ai/scripts/run_ci_tests.sh passed in Codespaces.
Container Python was 3.11.18.
All 398 tests passed in 9.590 seconds without failures, errors or skips.
Ten new methods cover destination/URL/response distinctions, peer checks,
headers/body/media/encoding rejection, redirect classification, transport
and timeout handling, and propagation through the actual HTTP parser,
fetcher and link agent using offline transports.

The three existing failure-detection checks passed.
pip check and git diff --check passed.
Test containers used external networking disabled with loopback available.
The image identifier printed by the runner was
sha256:d03b6d054df1091c04d08ad5c75adbd7d330b0bb324aafdd46b64a90dbcd9a47.

Documentation was updated after the successful implementation run.
This supersedes earlier pending classification notes and the older
policy-only application of unsafe_link_status.

DS-T-005 and DS-T-010 remain In progress.
Destination blocking is not a maliciousness verdict.
Real provider/source integration, minimal indicator privacy policy,
approved destination labels, deployment egress evidence and operational
measurements remain outstanding.

Implementation is recorded under
`fix(ds): distinguish blocked destinations from rejected responses`.
Resolve its resulting hash from Git history.
DS-T-011 remains Not started.

## 2026-12-20 embedding configuration identity validation

### Implemented scope

- Architecture decision 33 requires modelId, modelSlug, version and vectorSize.
- The shared-file loader now requires nonblank string modelId and version.
- modelSlug must match ASCII lowercase letters, digits and hyphens.
- vectorSize retains its positive-integer validation, excluding booleans.
- The internal configuration carries model_id and version to runtime loaders.
- Additional shared fields remain accepted. Reading does not modify the file.
- Existing fictional service and retrieval fixtures include the required identity.
- Invalid configuration stops application startup before the runtime loader.
- The public health response retains its established activeModel slug.

### Verified evidence

On the implementation working tree based on
66fbf83ae9a757eda8f49ddb150137fd4a6863fb, the locked Codespaces
Docker runner completed 404 tests in 10.138 seconds with no failures,
errors or skips. All three offline failure-detection checks passed.
Six new identity regression methods are included. The runner passed.
This documentation was added after that run.

### Remaining acceptance

DS-T-002 and DS-T-007 remain In progress.
No DE-owned configuration or model assets were created.
This validates configuration structure, not actual model identity,
revision availability, licensing, loaded-model dimensions or alias readiness.
The real loader must use the supplied model identity and revision, obtain
actual dimensions from loaded assets and verify the active collection.
The version field has no newly imposed SemVer or commit-hash syntax.
DE delivery, model loading and adapter/startup integration remain outstanding.
DS-T-011 has not started.

## 2026-12-20 DS-T-011 offline RAG checkpoint

### Implemented

- FactCheckClient internal interface and scripted offline stub.
- Raw replies have redacted representations and are not accepted as citations.
- Single-attempt lookup scrubs claims before client access.
- Lookup checks elapsed scrub time, timeout and caller-supplied response length.
- RAG claim processing reuses the existing scrubbed retrieval/source helpers.
- Multi-claim RAG processing isolates ordinary failures under one deadline.
- Cancellation, privacy failure, throttling and invalid model output propagate.
- Internal citations retain input positions and retained-source indices.
- Source deduplication preserves attribution; trimming is explicitly signalled.
- Empty evidence does not create a verdict or imply safety.

### Verified evidence

The locked Codespaces Docker runner passed all 438 tests in 11.354 seconds,
with no failures, errors or skips. Three offline failure-detection checks
passed. The checkpoint adds 34 test methods to the previous 404-test suite.
Tests use fictional records and explicit substitutes.
Documentation was updated after the successful implementation run.

### Explicit limitations

This is a partial RAG implementation, not the complete factResearcher.
The Fact Check lookup helper is not called by research_facts.
Provider reply decoding and trusted evidence conversion remain unimplemented.
No raw Fact Check reply can become a citation through this checkpoint.

The RAG selection callback receives an opaque retrieval batch.
Tests select known fictional positions. Actual content-based selection,
ranking and match verification need an explicit validated inspection
interface and evaluated policy; they are not implemented by fixed indices.

RagClaimResult and FactResearchResult expose approved source descriptors,
not a full evidence-text handoff for verdictWriter.
That handoff and semantic support evaluation remain outstanding.
Succeeded means this RAG execution finished, not that a claim is true,
evidence is sufficient or the full Fact Check branch completed.

Caller-supplied limits are not production defaults.
Response character limits are checked after client return; concrete transport
must bound reading before buffering. Cooperative async deadlines do not
preempt blocking synchronous callbacks.
One lookup attempt is implemented; no retry behavior is claimed.

Source approval callbacks and fake scrubbers do not prove real provenance,
licensing, PII removal or Python/.NET parity.
Provider choice, response schema and privacy terms remain OQ-14/X-02 work.
DE model/config/payload delivery and runtime integration remain outstanding.
No public response fields or shared DE schema were changed.
DS-T-011 remains In progress.

## 2026-12-20 DS-T-011 evidence inspection and handoff

### Implemented

- Trusted local selection code can inspect detached candidate text and
  batch-local indices, with immutable candidates and redacted representations.
- Inspection does not grant source approval or permit provider forwarding.
- Selected sources still require explicit provenance/license/display approval.
- Selected retained evidence text passes the supplied scrubber before handoff.
- Missing or failing evidence scrubbing propagates pii_scrub_failed.
- Internal agent results retain claim position, retrieval position, source
  position and scrubbed text.
- Global source deduplication remaps evidence positions.
- Evidence whose source is removed by the eight-source cap is omitted.
- Claim citations explicitly signal source trimming.
- No writer or external provider is called by the handoff.

### Verified evidence

Based on merged PR #81 at c2976c9bcf4412ceb36ee402faf53d8b11c02263,
the locked Codespaces Docker runner passed all 457 tests in 12.281 seconds.
There were no failures, errors or skips.
All three offline failure-detection checks passed.
This checkpoint adds 19 methods to the preceding 438-test suite.
Documentation was updated after the successful code run.

### Remaining scope

This checkpoint supersedes the earlier limitations stating that no candidate
inspection interface or evidence-text handoff exists. Both now exist.
Content-based selection is demonstrable through injected fictional policies;
a production ranking policy and semantic support evaluation are not supplied.

The writer must retain its provider privacy gate, prompt-injection handling,
token limits and timeout controls. Internal evidence is untrusted data.
A scrubber callback returning text does not prove real PII removal.

Raw Fact Check replies still have no trusted decoder or evidence conversion
and are not integrated into research_facts.
Provider selection/schema/privacy remain pending OQ-14/X-02.
DE rules, approved data, model assets, parity and runtime integration remain.
The public response contract and DE schema are unchanged.
DS-T-011 remains In progress.

## 2026-12-20 DS-T-011 optional Fact Check evidence integration

### Implemented scope

- An internal immutable candidate type carries evidence text, public source
  title/URL and adapter-supplied source/license metadata.
- This internal type defines no external provider or DE wire schema.
- A trusted injected decoder produces candidates, which are shape-checked.
- Explicit local selection and approval are required before source projection.
- Selected evidence is scrubbed before internal handoff.
- Raw replies never become citations directly.
- The agent can run an optional trusted Fact Check research callback after RAG.
- Ordinary branch failures preserve valid evidence and allow later work.
- Cancellation, pii_scrub_failed, rate_limited and invalid model output
  retain established propagation.
- One total agent deadline bounds both branches and all claims.
- Evidence records retain rag/fact_check origin.
- Citations merge per claim and remap to retained source positions.
- No retries, provider choice or network client are added.

### Verified evidence

Based on PR #82 merge 56b7c09db4e957b1b02821f38332ccb72f213a8a,
the locked Codespaces Docker runner passed all 479 tests in 13.709 seconds,
without failures, errors or skips.
All three offline failure-detection checks passed.
This checkpoint adds 22 methods to the previous 457-test suite.
Fictional adapters and policies are used. Documentation and agent docstrings
were updated after the successful implementation run.

### Current limitations and acceptance

This supersedes historical statements that no generic Fact Check decoder
boundary or agent integration exists. Those internal paths now exist.

A provider-specific transport and decoder still require OQ-14/X-02 decisions.
The optional callback is trusted local orchestration, not a raw provider
client; it must retain the scrub-gated lookup and evidence-validation path.
Callback metadata does not prove provenance, licensing or claim support.
Text scrubbing does not establish privacy of all source metadata.
Concrete transport must enforce reading limits before buffering.

No production ranking or semantic sufficiency policy is selected.
Real DE PII rules, config, model assets and approved data remain missing
from this implementation evidence; parity is not established by test doubles.
Writer/runtime integration and evaluated quality remain outstanding.
The service API and shared DE schemas are unchanged.

DS-T-011 remains In progress. This is an offline component checkpoint,
not production activation or full task acceptance.

## 2026-12-20 DS-T-011 explicit evidence ranking

### Implemented and verified

- rank_evidence_scores returns original candidate positions by descending score.
- Ties preserve input order and the explicit minimum score is inclusive.
- The caller must supply limit and minimum_score; no production defaults exist.
- Nonfinite scores, booleans and invalid policy values fail with fixed errors.
- Scores are not mutated, normalized or interpreted as confidence.
- Integration tests bind ranked positions to the same inspected RAG batch.
- A high score does not bypass source approval or evidence scrubbing.

The locked Codespaces Docker runner passed 487 tests in 13.760 seconds,
without failures, errors or skips. All three offline failure-detection checks
passed. Eight new methods supplement the preceding 479-test suite.
Documentation was updated after the successful implementation run.
Base revision: a14443a62fa1dc23dc4a2f5bce0e0824707010f3, PR #83 merge.

### Remaining acceptance

This is a reusable ranking mechanism, not a relevance or truth model.
It is available to injected selectors and is not automatically enabled.
Callers must compute local scores for the same candidate snapshot.
Production scoring, threshold calibration and semantic support evaluation
remain outstanding. No scoring provider or model was selected.

Concrete Fact Check transport/decoder and provenance/privacy approval,
DE artifacts, real PII rules/parity and runtime integration remain outstanding.
DS-T-011 remains In progress; this checkpoint does not establish full acceptance.

## 2026-12-20 DS-T-012 output and citation validation

### Implemented

- Strict internal writer JSON rejects duplicate keys, unsupported fields,
  invalid enums, nonfinite/boolean confidence and unknown evidence positions.
- category=null is accepted only with verdict=Unsure.
- Summary/reason code-point limits and display-format checks are enforced.
- Models cannot submit sources through this internal output format.
- Writer evidence snapshots detach source descriptors and scrub evidence text.
- Prompt views contain only evidence positions and scrubbed text.
- Bound drafts cannot resolve citations against a different snapshot.
- Per-reason citations resolve only to sources belonging to referenced evidence.
- Explicit local callbacks assess reason support and evidence sufficiency.
- No callback can authorize a non-Unsure verdict without evidence and reasons.
- Rejected non-Unsure proposals raise internal EvidenceInsufficient.
- No replacement confidence, wording or public error code is invented.
- Approved writer fields use the existing response assembler and contract.

### Verified evidence

The locked Codespaces Docker runner passed all 516 tests in 15.386 seconds.
There were no failures, errors or skips.
All three offline failure-detection checks passed.
This checkpoint adds 29 methods to the preceding 487-test suite.
Base revision: 7fa4419adfa67fdf3cf285d061c4261781c5bf2d.
Documentation was added after the successful implementation run.

### Remaining acceptance

No writer provider call, prompt or automatic abstention flow exists yet.
Support/sufficiency callbacks are fictional test policies, not semantic proof.
Summary support, Egyptian Arabic quality, output PII safety and confidence
calibration are not established by structural validation.
Numeric references require the caller to use the same ordered prompt snapshot.
The snapshot is an internal trusted-code boundary, not an adversarial sandbox.

An explicit Unsure result passes the existing AI success schema.
Actual HTTP and Backend Completed integration are not proven here.
General writer failure behavior remains OQ-19.
Do not treat EvidenceInsufficient as a new public service error.
No shared schema or public response fields were changed.
DS-T-012 remains In progress.

## 2026-12-21 Dedicated Data Science CI

### Implemented

- Independent Data Science CI workflow and ds-build-test job.
- Git-native relevant-path detection.
- Full offline checks on main pushes and manual dispatch.
- Locked Docker test runner with shared DE PII integration.
- Existing Backend and DE workflows preserved.

### Verified evidence

- Local DS tests: 516/516 passed.
- Offline failure-detection checks: 3/3 passed.
- Shared PII v1.0.0: 40/40 passed.
- PR #97: all four checks passed.
- Main CI: passed in 51 seconds.

Implementation commit: a4869a5.
Merge commit: 8a529ba.
PR workflow run: 50892747574.
Main workflow run: 50893315343.

### Acceptance and limitations

Dedicated CI implementation and hosted execution are complete.
DS-T-020 remains In progress pending full acceptance review.
Shared PII compatibility does not prove production H-01 enforcement
or .NET parity.

No branch protection, required-check or CODEOWNERS changes.
No existing DS task is closed by this checkpoint.

## 2026-12-21 DS-T-012 offline writer integration

### Implemented scope

- Registered verdict-writer-v1 draft prompt with SHA-256 verification.
- Verified prompt version and file-path binding.
- Separated trusted instructions from untrusted input and evidence.
- Integrated verdict generation with the existing LLM adapter.
- Reused the existing PII gate and local link-redaction mechanism.
- Scrubbed input and evidence before token counting and provider calls.
- Excluded source metadata from the model prompt.
- Rejected generated summaries and reasons requiring PII redaction.
- Preserved fail-closed behavior when the scrubber fails.
- Bound generated evidence references to the original ordered snapshot.
- Integrated explicit reason-support and evidence-sufficiency callbacks.
- Assembled accepted verdicts through the existing response contract.
- Accepted explicit Unsure results with a null category.
- Rejected unsupported non-Unsure verdicts.
- Preserved provider errors instead of fabricating Unsure responses.
- Reused shared token accounting and bounded retry behavior.
- Enforced deadline checks across generation and final assembly.

### Internal modules

| Module | Responsibility |
|---|---|
| writer_prompt.py | Verified prompt loading, rendering and client wrapper |
| writer_privacy.py | Writer input and output privacy checks |
| verdict_writer.py | Gated generation and policy-controlled response assembly |

### Verified evidence

Base revision: 58f081555906d5b701ae65a138db68afbaa51705.

The locked Codespaces Docker CI runner completed successfully.

| Verification | Result |
|---|---|
| Python runtime | 3.11.18 |
| Dependency consistency | PASS |
| Previous regression suite | 516/516 |
| New verdict writer tests | 26/26 |
| New writer prompt tests | 11/11 |
| Full regression suite | 553/553 |
| Offline failure-detection checks | 3/3 |
| Shared PII v1.0.0 cases | 40/40 |

This checkpoint adds 37 test methods to the preceding 516-test suite.

Test image:
sha256:f56c7136a05c9ca846e8e53322d4ca6ddd7ec856f6fa67c0ca8b6964af30f6f5

The existing Starlette deprecation warning does not fail the suite.
No dependency changes were introduced to address that warning.

### Remaining acceptance and limitations

This checkpoint supersedes earlier statements that no writer prompt
or provider-call integration exists. Both now exist as offline components.

- Provider execution is verified using fictional offline test clients.
- No production LLM provider or model has been selected.
- Prompt separation does not establish resistance to all prompt injections.
- Privacy checks do not establish complete PII detection.
- Shared PII verification covers v1.0.0, not v1.1.0.
- Shared PII case parity does not establish production H-01 enforcement.
- Support and sufficiency callbacks remain trusted injected policies.
- Production semantic support and summary verification remain outstanding.
- Egyptian Arabic output quality requires evaluation.
- Confidence calibration and production thresholds remain unresolved.
- Explicit Unsure is supported; automatic abstention is not implemented.
- Synchronous callbacks cannot be interrupted by deadline checks.
- Late successful results are rejected after deadline expiration.
- Full orchestrator, HTTP and Backend Completed integration remain pending.
- General writer failure behavior remains subject to OQ-19.

No public API fields, shared schemas or public error codes were changed.
EvidenceInsufficient remains an internal exception.

DS-T-012 remains In progress.
This checkpoint is not production activation or full task acceptance.

## 2026-12-22 DS-T-013 offline orchestration

- Base revision ed70d63377573996e9a41058cef95a856460ff2f.
- Added request-local sequential coordination and text/link/image paths.
- Preserved ordinary failure isolation and raised fatal-error propagation.
- Added contract validation and exact final agent-status checks.
- Added short-OCR bypass and internal OCR response capping.
- Locked Linux suite passed 611 tests in 19.792 seconds.
- Added 58 methods to the previous 553-test suite.
- Three failure-detection checks and 40 shared PII v1.0.0 cases passed.
- Documentation was added after the successful implementation run.
- architecture/ORCHESTRATOR.md records test substitutes and remaining acceptance.
- Threat Feed evidence conversion and production integration remain open.
- Sequential execution is an offline choice; PD-02/03 remain unresolved.
- DS-T-013 remains In progress.

### Bilingual Runtime Draft — BIL-01

- Date: 2026-12-24
- Owner: Amr Nabil
- Branch: feat/ds-bilingual-runtime-draft
- Base commit: d39e72837ecc76f897b2cbe4839d6c1f2e03ae35
- Status: Offline checkpoint verified; activation pending.

#### Implementation

- Added an explicit BilingualDraftResponseContract.
- Preserved the default single-language ResponseContract.
- Validated Arabic and English explanations independently.
- Preserved paired reasons, source ordering and detached response assembly.
- Kept the active OpenAPI contract and existing API behavior unchanged.
- Added 14 independent runtime test methods.

#### Verification

- Environment: Google Cloud Shell with locked Docker test images.
- Container Python: 3.11.18.
- Linux test suite: 654 passed in 34.660 seconds.
- Real local OCR integration: 10 passed in 16.677 seconds.
- Total: 664 passing test methods.
- Shared DE/DS PII v1.1.0: 56/56 contract cases passed.
- All three offline failure-detection checks passed.
- Dependency consistency: passed.
- No failed tests.

#### Remaining Work

- Bilingual verdict parsing and request-local evidence binding.
- Registered bilingual writer prompt and output privacy validation.
- Bilingual short-OCR response.
- Offline pipeline integration and measurement tooling.
- Language quality and semantic evidence-support evaluation.
- Required VPS latency and token measurements.
- Team approval before contract activation.

The bilingual contract remains inactive. Shared PII contract-case
success does not establish complete PII detection or production H-01
acceptance. No external provider or production policy was approved
by this checkpoint.

### Bilingual Runtime Draft — BIL-02

- Date: 2026-12-24
- Owner: Amr Nabil
- Branch: feat/ds-bilingual-runtime-draft
- Previous checkpoint: bbb571f
- Status: Offline checkpoint verified; activation pending.

#### Implementation

- Added immutable bilingual explanation pairs.
- Added an explicit bilingual verdict parser.
- Reused strict JSON validation without changing the active parser behavior.
- Enforced independent Arabic and English explanation limits.
- Preserved request-local evidence binding and citation resolution.
- Required independent support checks for both language variants.
- Provided detached evidence copies to each support callback.
- Preserved shared evidence references and public source attribution.
- Preserved explicit Unsure behavior without automatic confidence rewriting.
- Added 20 bilingual verdict test methods.

#### Verification

- Environment: Google Cloud Shell with locked Docker test images.
- Linux test suite: 674 passed in 36.708 seconds.
- Real local OCR integration: 10 passed in 17.322 seconds.
- Total: 684 passing test methods.
- Shared DE/DS PII v1.1.0: 56/56 cases passed.
- Full AI test runner: passed.
- Git diff check: passed.
- No failed tests.

#### Remaining Work

- Registered bilingual writer prompt.
- Independent output privacy checks for both languages.
- Bilingual short-OCR response.
- Offline writer and pipeline integration.
- Semantic support and translation quality evaluation.
- Required latency and token measurements.
- Team approval before activation.

The bilingual parser remains an explicit inactive draft path.
Support callbacks establish offline control flow only.
No production semantic policy, confidence formula, external provider,
or public contract activation is introduced by this checkpoint.

## BIL-03 — Bilingual Writer Prompt and Privacy Integration

- Date: 2026-12-24
- Owner: Amr Nabil
- Branch: feat/ds-bilingual-runtime-draft
- Previous checkpoint: c735998
- Status: Offline implementation and verification completed.
- Public contract activation: Pending.

### Implemented

- Added the independent verdict-writer-v2-bilingual-draft prompt.
- Registered the prompt with SHA-256 content verification.
- Preserved the existing single-language writer prompt.
- Added an explicit bilingual prompt loader.
- Added generate_bilingual_verdict and write_bilingual_verdict.
- Reused existing generation, retry, deadline and token accounting logic.
- Added explicit active/draft contract separation.
- Preserved request-local evidence binding and citation resolution.
- Applied independent privacy checks to Arabic and English explanations.
- Preserved fail-closed behavior for detected privacy failures.
- Added 18 automated bilingual writer and prompt tests.

### Verification

Executed:

    bash ai/scripts/run_ci_tests.sh

Results:

- Linux automated tests: 692 passed in 39.060 seconds.
- Real local OCR integration tests: 10 passed in 17.158 seconds.
- Total automated tests: 702 passed.
- Shared DE/DS PII contract v1.1.0: 56/56 cases passed.
- Offline failure-detection checks: 3/3 passed.
- Git diff check: passed.
- Full AI test runner: passed.

### Design Decisions

- The bilingual writer uses explicit internal entry points.
- Shared internal functions avoid duplicating generation logic.
- The bilingual prompt is registered separately from the active prompt.
- Both reason language variants share the same evidence references.
- Existing single-language call behavior remains covered by regression tests.
- Public Python wrapper signatures now use keyword option forwarding.

### Remaining Limitations

- No production LLM provider was selected or contacted.
- Mock replies do not establish real bilingual generation quality.
- Translation equivalence and semantic evidence support remain unverified.
- Shared PII case success does not establish complete PII detection.
- Production H-01 privacy acceptance remains pending.
- Active writer prompt identity is not newly enforced by this checkpoint.
- Real-provider token estimation and latency remain unmeasured.
- Short OCR and full pipeline bilingual integration remain pending.
- The active OpenAPI v1.0.0 contract remains unchanged.
- Bilingual activation requires measurement and team approval.

### Next Checkpoint

BIL-04 — Bilingual Short OCR Response.

## BIL-04 — Bilingual Short OCR Response

- Date: 2026-12-24
- Owner: Amr Nabil
- Branch: feat/ds-bilingual-runtime-draft
- Previous checkpoint: 45d8e83
- Status: Offline implementation and verification completed.
- Public contract activation: Pending.

### Implemented

- Added bilingual short-OCR response support.
- Preserved the active single-language response.
- Reused the exact Arabic and English draft fixture summaries.
- Preserved the existing five non-whitespace Unicode code point threshold.
- Preserved the Unsure verdict, null category and zero confidence.
- Preserved empty reasons, sources, extracted fields and OCR text.
- Preserved all agent statuses as Skipped.
- Verified the short-OCR analysis bypass and zero token consumption.
- Verified that short raw OCR text is not exposed in the response.
- Verified readable text continues to the analysis stage.
- Added 12 automated bilingual short-OCR tests.

### Verification

Executed:

    bash ai/scripts/run_ci_tests.sh

Results:

- Linux automated tests: 704 passed in 40.418 seconds.
- Real local OCR integration tests: 10 passed in 16.857 seconds.
- Total automated tests: 714 passed.
- Shared DE/DS PII contract v1.1.0: 56/56 cases passed.
- Git diff check: passed.
- Full AI test runner: passed.

### Design Decisions

- Response language shape is selected by the internal contract instance.
- No language flag or request header was introduced.
- No changes were required in the existing image pipeline.
- Existing OCR thresholds and active response behavior were preserved.

### Remaining Limitations

- New bilingual pipeline tests use injected OCR and analysis adapters.
- Existing real OCR integration tests remain unchanged.
- Real bilingual generation quality remains unverified.
- Full bilingual text, link and readable-image pipeline integration is pending.
- Production H-01 privacy acceptance remains pending.
- The active OpenAPI v1.0.0 contract remains unchanged.
- Bilingual activation requires measurement and team approval.

### Next Checkpoint

BIL-05 — Bilingual Pipeline Integration.

## BIL-05 — Bilingual Pipeline Integration

- Date: 2026-12-24
- Owner: Amr Nabil
- Branch: feat/ds-bilingual-runtime-draft
- Previous checkpoint: bf5ef62
- Status: Offline integration and verification completed.
- Public contract activation: Pending.

### Implemented and Verified

- Integrated the bilingual draft writer with existing text components.
- Integrated the bilingual draft writer with existing link components.
- Verified readable-image analysis through the existing text pipeline.
- Verified bilingual short-OCR bypass behavior.
- Verified retrieved evidence and request-local source citations.
- Verified paired Arabic and English reasons.
- Verified message provider and retrieval failure handling.
- Verified unsafe link destination and transport failure handling.
- Verified request-local evidence and token budget isolation.
- Verified active contract rejection of bilingual responses.
- Verified shared deadline enforcement.
- Verified token budget exhaustion before provider invocation.
- Verified writer failure without fabricated fallback responses.
- Verified privacy failure propagation before provider invocation.
- Added 15 offline integration test methods.

### Added Files

- ai/tests/test_bilingual_text_components.py
- ai/tests/test_bilingual_link_components.py
- ai/tests/test_bilingual_pipeline_safety.py

### Verification

Executed:

    bash ai/scripts/run_ci_tests.sh

Results:

- Linux automated tests: 719 passed in 44.694 seconds.
- Real local OCR integration tests: 10 passed in 18.403 seconds.
- Total automated tests: 729 passed.
- New BIL-05 tests: 15 passed.
- Shared DE/DS PII contract v1.1.0: 56/56 cases passed.
- Git diff check: passed.
- Full AI test runner: passed.

### Design Decisions

- Reused existing contract-aware pipeline components.
- Kept the orchestrator and all three pipeline modules unchanged.
- Used explicit bilingual writer wiring inside offline integration tests.
- Preserved existing single-language integration tests.
- Preserved existing agent ordering and error propagation.
- Introduced no public schema, route or error code changes.

### Remaining Limitations

- Integration wiring is verified in tests, not production HTTP routes.
- Provider responses and translations are scripted fictional examples.
- Semantic support and sufficiency policies remain injected test policies.
- Request isolation tests use independently configured local adapters.
- Contract mismatch is rejected during final response validation,
  not necessarily before writer invocation.
- Real bilingual generation quality remains unverified.
- Real OCR regression tests do not establish production bilingual quality.
- Threat Feed evidence conversion remains unresolved.
- Production H-01 privacy acceptance remains pending.
- Production provider selection and runtime wiring remain pending.
- Public writer failure and token exhaustion policies remain pending.
- No real provider latency or token consumption measurements were made.
- Active OpenAPI v1.0.0 remains unchanged.
- Activation requires measurement and team approval.

### Next Checkpoint

BIL-06 — Bilingual Measurement Tooling.

## BIL-06 - Offline Bilingual Benchmark

- Date: 2026-12-24
- Owner: Amr Nabil
- Status: Offline tooling verified
- Production acceptance: Pending

### Delivered

- Benchmark metrics and percentile aggregation.
- Single-language and bilingual benchmark runner.
- Text, link and image pipeline measurements.
- 23 additional automated tests.
- Benchmark documentation and JSON evidence.

### Verification

- Main regression suite: 742 passing tests.
- Real OCR integration: 10 passing tests.
- Total: 752 passing test methods.
- Shared PII verification: PASS.
- Measured scans: 120.
- Valid responses: 120/120.
- Failed scans: 0.
- Excluded warm-up scans: 18.

### Evidence

- docs/data-science/benchmarks/BILINGUAL_BENCHMARK.md
- docs/data-science/evidence/benchmarks/bilingual-offline-benchmark.json

### Remaining limitations

Measurements use scripted providers and synthetic UTF-8
byte units, not real model tokens. OCR and retrieval are
simulated within the benchmark.

Production privacy, semantic quality, real provider usage
and target VPS measurements remain pending.

The active contract remains 1.0.0.
The bilingual contract remains an inactive 1.1.0-draft.

BIL-07 requires measurement and explicit team approval.

### Runtime API Integration — RT-02: Runtime Foundation

**Status:** Offline runtime foundation verified.

Implemented:
- Runtime Dockerfile with pinned Python dependencies.
- Arabic and English Tesseract OCR packages.
- Non-root execution and explicit service entrypoint.
- Constant-time service authentication helper.
- Explicit offline-integration runtime mode.
- Health endpoint with degraded dependency status.
- Request ID propagation and structured logging.
- Rejection of missing runtime mode and service key.
- Rejection of unsupported production mode.

Verification:
- Main regression suite: 657 passing tests.
- Real OCR integration: 10 passing tests.
- Total automated tests: 667 passing tests.
- Shared PII contract cases: 56/56 passing.
- CI failure-detection checks: 3/3 passing.
- Docker health endpoint: HTTP 200.
- Read-only filesystem and network isolation verified.
- Non-root container user: 10001:10001.

Limitations:
- Production runtime remains disabled.
- The offline activeModel value is provisional.
- Analysis endpoints and provider wiring remain pending.
- Authentication helper is not yet wired to analysis routes.
- Shared PII parity does not establish production H-01 readiness.
- Startup error sanitization and security audit remain pending.
- The active OpenAPI contract remains unchanged.

Next: RT-03 — Text Endpoint.

### RT-03 - Text HTTP Endpoint Integration

**Status:** Implemented and verified with offline test adapters.

Implemented:
- Authenticated POST /v1/analyze/text endpoint.
- Arabic, English, and mixed-language input validation.
- Unicode-aware content limits and bounded JSON reading.
- Duplicate JSON key and invalid constant rejection.
- Request-local token budgets and analysis deadlines.
- Pipeline-to-HTTP response extraction and validation.
- Integration with the active v1.0.0 response contract.
- Safe error responses and request ID propagation.
- Authentication before request body processing.
- Content-free request logging verification.
- Explicit executor dependency injection.

Verification:
- Request validation: 9 passing tests.
- Bounded JSON reader: 13 passing tests.
- Analysis bridge: 10 passing tests.
- Text executor: 6 passing tests.
- Text HTTP integration: 17 passing tests.
- Total new tests: 55.
- Full main suite: 712 passing tests.
- Real OCR integration: 10 passing tests.
- Shared PII contract cases: 56/56 passed.
- CI failure-detection checks: 3/3 passed.
- Full locked Docker CI runner passed.

Limitations and pending integration:
- Default runtime returns ai_unavailable without an executor.
- Successful pipeline tests use synthetic agent adapters.
- Production providers and H-01 remain unverified.
- Shared PII case parity does not establish complete PII coverage.
- The 64 KiB JSON limit and 5-second body timeout are provisional.
- The 20-second analysis deadline remains provisional.
- Token budget exhaustion mapping remains pending OQ-30.
- Log privacy verification covers the tested request path.
- The active API contract remains unchanged.
- Bilingual response activation remains pending.
- Runtime Docker HTTP smoke testing remains pending RT-08.

Next phase: RT-04 - Link HTTP Endpoint Integration.

### RT-04 - Link HTTP Endpoint Integration

**Status:** Implemented and verified with offline test adapters.

Implemented:
- Authenticated POST /v1/analyze/link endpoint.
- URL validation against the active API contract.
- URL normalization through existing link selection.
- Bounded JSON reading and request-local token budgets.
- Link pipeline execution and response contract validation.
- Safe error mapping and fail-closed privacy error propagation.
- Runtime registration with explicit executor injection.

Verification:
- URL request validation: 5 passing tests.
- Link executor: 5 passing tests.
- Link HTTP integration: 10 passing tests.
- Combined link test suite: 66/66 passed.
- Tests executed in Docker with networking disabled.

Limitations:
- Default runtime returns ai_unavailable without an executor.
- URL validation does not authorize external fetching.
- H-05 fetch protection remains mandatory.
- Production providers and H-01 remain unverified.
- Analysis deadlines and budget exhaustion mapping are provisional.
- Full regression CI deferred until RT-05.

Next phase: RT-05 - Image HTTP Endpoint Integration.

### RT-05 - Image HTTP Endpoint Integration

**Status:** Implemented and verified with offline test adapters.

Implemented:
- Authenticated POST /v1/analyze/image endpoint.
- Bounded in-memory multipart upload processing.
- File size and supported media type enforcement.
- Multipart completion and single-file validation.
- Integration with the existing image analysis pipeline.
- Local OCR adapter with explicit resource limits.
- Request-local token budget and analysis deadline.
- Short OCR bypass and fail-closed error propagation.

Verification:
- 14 new image endpoint and executor tests.
- Full regression CI passed.
- Shared PII integration passed.
- All 10 real OCR integration tests passed.

Limitations:
- Default runtime still requires explicit executor configuration.
- End-to-end HTTP with real OCR remains pending.
- Concurrent upload resource limits require further verification.
- H-06 limits and runtime deadlines remain provisional.
- Production provider integration and H-01 remain pending.

Next phase: RT-06 - Offline Runtime Adapters.

### RT-06 - Offline Runtime Adapters

**Status:** Implemented and verified for offline integration.

Implemented:
- Shared offline executor factory for text, link and image.
- Explicit integration-only Unsure responses.
- Real local OCR through the HTTP image endpoint.
- No external LLM, retrieval or URL fetching.
- Explicit offline runtime entrypoint.

Verification:
- All 6 offline runtime tests passed.
- Real Docker HTTP smoke tests passed for all four routes.
- Arabic and English text requests passed.
- Real blank-image OCR request passed.
- Non-root execution verified with UID 10001.
- Network-isolated container execution verified.
- Idle memory usage: 39.07 MiB of 768 MiB.

Limitations:
- Offline responses do not establish semantic model quality.
- Health remains degraded.
- Readable Arabic and English OCR over HTTP requires further testing.
- Concurrent resource usage remains unverified.
- Production providers and H-01 remain pending.

Next phase: RT-07 - Bilingual Runtime Integration.

### RT-07 - Bilingual HTTP Runtime Integration

**Status:** Implemented and verified in offline integration mode.

#### Implementation

- Integrated all six bilingual draft implementation commits.
- Preserved both implementation progress histories.
- Preserved the active v1.0.0 OpenAPI contract.
- Added explicit startup-only runtime mode selection:
  - offline-integration: active single-language contract.
  - offline-bilingual-draft: experimental bilingual contract.
- Connected contract-specific offline writers to all analysis routes.
- Included the bilingual draft schema in the runtime Docker image.
- Distinguished runtime modes through health metadata.
- Preserved authentication and offline execution boundaries.
- Added no request language flags or language-selection headers.

#### Verification

- 860 main tests passed.
- 10 real OCR integration tests passed.
- Shared PII integration passed.
- Full CI runner passed.
- Total: 870 passing test methods.
- Verified bilingual text, link and image HTTP responses.
- Verified Arabic, English and mixed-language text inputs.
- Verified active contract isolation and authentication.

#### Remaining limitations

- Bilingual HTTP OCR tests use injected OCR results.
- Real bilingual Docker HTTP OCR verification remains pending.
- Offline adapters do not perform semantic analysis.
- Production providers and H-01 approval remain pending.
- Health remains degraded in offline integration modes.
- The active bilingual contract has not been approved or promoted.
- Production latency, token consumption and quality remain unverified.

**Next:** RT-08 - Docker Smoke and Integration Verification.

### RT-08 - Docker Smoke and Integration Verification

**Status:** Implemented and verified for offline integration.

#### Runtime verification

- Built and executed both runtime modes using the same Docker image.
- Verified active v1.0.0 and experimental v1.1.0-draft isolation.
- Verified health, text, link and image HTTP endpoints.
- Verified authentication and invalid request rejection.
- Corrected startup logging version identification.
- Preserved reproducible runtime smoke test scripts.

#### OCR and upload verification

- Sequential real OCR HTTP: 16/16 checks across two rounds.
- English, Arabic, mixed-language and blank synthetic images.
- Concurrent real OCR HTTP: 8/8 checks.
- Upload validation: 8/8 checks.
- Fragmented HTTP uploads: 8/8 checks.
- Verified chunk sizes of 1, 7 and 64 bytes.
- Verified rejection of truncated chunked multipart uploads.

#### Resource measurements

- Container memory limit: 768 MiB.
- CPU limit: one CPU per container.
- Initial idle memory: approximately 39 MiB per container.
- Observed single-language peak memory: 227.57 MiB.
- Observed bilingual peak memory: 209.92 MiB.
- Sequential OCR latency: approximately 1.3-1.5 seconds.
- Four concurrent OCR requests: approximately 7.2-9.4 seconds.
- No observed OOM events or container restarts.

#### Security verification

- Non-root UID and GID 10001.
- Read-only root filesystem.
- Writable temporary filesystem.
- Isolated network.
- All Linux capabilities dropped.
- No-new-privileges enabled.
- Seccomp filtering enabled.
- PID limit of 64.
- No matching synthetic sensitive content in inspected logs.

#### Limitations

- Runtime remains an offline integration service.
- OCR measurements use synthetic images.
- Concurrent testing is limited to four requests per container.
- Measurements are not production VPS benchmarks.
- HTTP chunking does not guarantee identical ASGI chunk boundaries.
- Privacy log checks do not establish complete H-01 compliance.
- Production providers and bilingual contract approval remain pending.
- Full CI passed before the final startup logging adjustment.
- Final Docker smoke tests passed after that adjustment.

**Next:** RT-09 - Backend Handoff.

### RT-09 - Backend Integration Handoff

**Status:** Offline implementation and verification complete.
Pull request and Backend acceptance pending.

#### Deliverables

- Backend integration guide.
- Docker runtime configuration and startup instructions.
- Current and experimental bilingual contract documentation.
- Reproducible private network integration tests.
- Preserved runtime and CI verification evidence.
- Separate DS-T-017 model quality schema handoff via PR #127.

#### Verification

- Synchronized the runtime branch with upstream main.
- Reviewed Backend AiGateway and AiOptions compatibility.
- Verified Docker DNS resolution using rasid-ai:8000.
- Verified both runtime modes across an internal Docker network.
- Passed 14/14 cross-container HTTP checks.
- Passed 860 main tests and 10 real OCR integration tests.
- Passed all 56 shared PII reference checks.
- No Backend source files modified.

#### Remaining Dependencies

- Backend C# end-to-end integration and acceptance.
- Runtime pull request review.
- H-01 production privacy compliance.
- Approved external providers and processing permissions.
- Production retrieval and embedding integration.
- Bilingual contract activation approval.
- Production performance and model quality evaluation.

The offline runtime is ready for synthetic Backend integration
testing. This does not establish production readiness or close
the outstanding Data Science implementation tasks.

### DS-T-017 - Draft Model Quality Report Contract

- Status: In progress.
- Checkpoint: Draft schema and synthetic examples implemented.
- Branch: feat/ds-t-017-model-quality-schema
- Contract approval: H-07 pending.

#### Implemented

- JSON Schema Draft 2020-12 with reportSchemaVersion 1.
- Separate synthetic examples for open and egy test sets.
- Required category and Unsure metrics.
- Optional verdict and calibration metrics.
- Version, timestamp, numeric and class constraints.
- Confusion matrix structure and unique class validation.
- Contract documentation and locked Docker test integration.
- No changes to the active inference API contract.

#### Verification

- Main test suite: 666 passed.
- New model quality contract tests: 26 passed.
- OCR integration suite: 10 passed.
- Total automated tests: 676 passed.
- Shared PII integration: PASS.
- Full CI runner: PASS.

#### Remaining Work

- Backend review and formal H-07 approval.
- Semantic metric validation and abstention denominator rules.
- Metrics computation and evaluation harness.
- Arabic, English and mixed-language evaluation.
- Dataset version checks and leakage prevention.
- Reproducible evaluation using approved test sets.
- Real model quality reports and publication integration.

The example reports contain synthetic values only.
They do not establish measured model quality or approved thresholds.
DS-T-017 remains in progress.

#### Backend Review Follow-up - 2026-12-25

- Integrated main after the merge of PR #132.
- Preserved runtime and bilingual implementation records.
- Resolved the documentation conflict.
- Restricted datasetVersion to 1-64 ASCII characters.
- Applied the Backend-requested version pattern.
- Explicitly rejected whitespace and trailing newlines.
- Preserved all other version field constraints.
- Updated both synthetic example reports.
- Added five dataset version regression test methods.

Verification:

- Main test suite: 891 passed in 45.408 seconds.
- Model quality contract tests: 31 passed within the main suite.
- OCR integration: 10 passed in 15.529 seconds.
- Total automated tests: 901 passed.
- Offline failure-detection checks: 3/3 passed.
- Shared PII integration: PASS.
- Full local CI: PASS.

GitHub CI and final Backend review remain pending.
Formal H-07 approval remains pending.
DS-T-017 remains In progress.


## 2026-12-25 DS-T-001 closure

Reviewed baseline: ec88129c57c0a69a039f7c808938448930739172.

Backend 1 and Backend 2 approved the current 1.0.0 OpenAPI
contract and stub responses through a unified Backend Lead review.

The contract baseline is frozen. Subsequent changes require CHG.
Invalid X-Request-Id behavior returning HTTP 400 is accepted.

Residual error.details, UserReports title and unavailable activeModel
decisions remain documented and are non-blocking for Backend acceptance.

The bilingual draft, X-12 decisions and DS-T-019 acceptance remain
separate. No independent UX approval is claimed.

See contracts/DS-T-001_CONTRACT_REVIEW.md for the full acceptance record.

This closure supersedes historical pending Backend review statements.
The Complete status takes effect when this closure change is verified
and merged.

Completion accounting after merge: 1 of 24 tasks.
Foundation closure accounting after merge: 1 of 14 tasks.

## 2026-12-25 DS-T-003 runtime observability checkpoint

Status: In progress.

Implemented runtime RequestCounters integration for both
offline-integration and offline-bilingual-draft modes.

Verification:

- Five new runtime tests passed.
- Seven existing observability tests passed.
- Arabic, English and mixed-language logging privacy verified.
- Request correlation and counter isolation verified.
- No public API or monitoring stack changes.

Evidence: docs/data-science/evidence/runtime/runtime-observability.log.

Remaining: production dependency logging, agent/provider
observability, patternsVersion integration and OQ-33 alert decisions.

## 2026-12-25 Shared PII initialization checkpoint

Related tasks: DS-T-003 and DS-T-004.
Status: In progress.

Implemented:

- Shared DE Python reference implementation adapter.
- Explicit patterns version 1.1.0 validation.
- Fail-closed initialization and scrubber error handling.
- Safe patternsVersion startup metadata.
- Optional initialization in both offline runtime modes.
- Read-only shared DE test mount in the DS CI runner.

Verified:

- 56 of 56 shared contract cases.
- 26 focused test methods during initial adapter verification.
- 17 focused test methods during runtime integration verification.
- Arabic, English and mixed-language synthetic inputs.

These scoped runs overlap and are not additive unique test counts.

Evidence:

- docs/data-science/evidence/privacy/shared-pii-integration.log
- docs/data-science/evidence/privacy/shared-pii-runtime.log

Remaining:

- End-to-end analysis pipeline scrubber wiring.
- Agent and provider operational counters.
- Production dependency and deployment verification.
- TD-AI-02, H-01 and OQ-33 decision requirements.

Shared case conformance does not establish complete PII detection.
External processing remains unauthorized by this checkpoint.

## 2026-12-25 Component observability checkpoint

Task: DS-T-003.
Status: In progress.

Implemented:

- Thread-safe aggregate agent and provider counters.
- Request-scoped counter binding with ContextVar.
- Independent counters per runtime application.
- Orchestrator instrumentation for final agent outcomes.
- LLM adapter instrumentation after privacy and budget gates.
- Separate accounting for retry attempts.
- Preservation of cancellation and fatal error propagation.
- Multilingual offline runtime verification.

Verification:

- Component counters and instrumentation: 19/19.
- Orchestrator: 8/8.
- Agent runner: 9/9.
- LLM adapter: 14/14.
- LLM retries: 7/7.
- Runtime counters: 5/5.
- Total focused test methods: 62/62.
- Full Linux CI, shared PII and local OCR checks passed.

Evidence:

- docs/data-science/evidence/runtime/component-counters.log
- docs/data-science/evidence/runtime/component-instrumentation.log
- docs/data-science/evidence/ci/observability-full-ci.log

Remaining closure requirements:

- Production runtime dependency integration.
- Production operational verification.
- OQ-33 monitoring and alert decisions.
- Outstanding DS-T-002 dependencies.

No external provider, production deployment or H-01 approval
is claimed by this checkpoint.

## DS-T-003 — Backend v1 monitoring decision

Decision recorded: 2026-12-25.

Backend confirmed the following v1 scope:

- BD-30 health monitoring is sufficient for monitoring and logging.
- Degraded health does not prevent scan acceptance.
- No alert thresholds are required from rasid-ai in v1.
- Production monitoring verification is deferred to DS-T-019.
- Production dependency logging is deferred to DS-T-019.
- No new monitoring stack or API contract change is introduced.

This agreement does not constitute X-12 approval and does not
close monitoring decisions beyond v1.

### Implementation evidence

- PR #139 merged into main.
- Merge commit: 956c9575e9f0ce01e0949602a6f99d8c2d6bbbc4.
- 927 Linux test methods passed.
- 10 real local OCR integration test methods passed.
- 56 shared PII contract cases passed.
- All four PR CI checks passed.

### Closure condition

Status: In progress.

The v1 logging and observability baseline is implemented,
verified and merged.

DS-T-003 may be marked Complete only after DS-T-002 is Complete
or an explicitly approved written exception is recorded.

The deferred production verification requirements remain
tracked under DS-T-019.

## DS-T-002 — Model asset acquisition checkpoint

Date: 2026-12-25.

Status: In progress.

### Implemented components

- `model_assets.py`: pinned model metadata validation,
  identifier validation, license metadata validation and
  compatibility with the shared embedding configuration.
- `asset_integrity.py`: streaming SHA-256 verification,
  required file validation and unsafe path rejection.
- `model_acquisition.py`: staged acquisition, verified
  snapshot reuse, strict file inventory, failure cleanup
  and publication after integrity verification.

### Verification evidence

- 10 model metadata test methods passed.
- 12 asset integrity test methods passed.
- 10 model acquisition test methods passed.
- 11 embedding configuration regression methods passed.
- 31 model quality contract regression methods passed.
- All focused tests executed in Linux containers.
- Test execution used disabled container networking.
- No real model weights were downloaded.

Evidence files:

- `evidence/models/model-assets-validation.log`
- `evidence/models/model-asset-integrity.log`
- `evidence/models/model-acquisition.log`

### Implementation constraints

The asset metadata format and snapshot directory naming
are internal DS implementation choices, not approved
shared DE contracts.

The current implementation assumes trusted checksums,
validated metadata and exclusive management of the asset
directory. Concurrent mutation protection is not established.

License metadata validation does not establish legal
license approval or model provenance.

The current revision comparison assumes that the shared
configuration version contains a full commit SHA.
This assumption requires DE confirmation.

### Remaining work

- Confirm DE model identity, revision, license and config.
- Implement the real pinned download adapter and CLI.
- Verify Arabic and English OCR assets.
- Implement the offline embedding loader.
- Verify the actual loaded model vector dimension.
- Integrate production startup and dependency checks.
- Verify read-only asset mounting and offline operation.
- Measure CPU, RAM, storage and startup requirements.
- Complete security tests and full CI.
- Coordinate shared asset layout and Compose integration.

Arabic, English and mixed-language support remain required
for subsequent model integration and evaluation.

DS-T-002 remains In progress. DS-T-003 official closure
remains dependent on DS-T-002 completion or an approved
written exception.

## DS-T-002 — Download CLI and bilingual OCR checkpoint

Date: 2026-12-25.

Status: In progress.

### Implemented

- Pinned model download adapter with explicit file inventory.
- Embedding asset CLI with validation-only and download modes.
- Arabic and English OCR asset integrity verification.
- Pinned OCR package initialization and checksum verification.
- Idempotent initialization and corruption rejection.

### Verification

- 12 pinned download adapter tests passed.
- 9 fetch models CLI tests passed.
- 11 OCR asset verification tests passed.
- 10 OCR initialization unit tests passed.
- 10 real OCR integration tests passed with read-only
  model volume and disabled networking.
- Arabic, English and mixed-language OCR verified
  using synthetic integration fixtures.
- Corrupted OCR assets rejected without overwrite.

### OCR asset provenance

- Source: Debian trixie packages.
- Tesseract engine: 5.5.0-1+b1.
- Arabic package: 1:4.1.0-2.
- English package: 1:4.1.0-2.
- SHA-256 digests recorded in ocr_initialization.py.
- Package copyright documents preserved in
  evidence/ocr/ocr-package-licenses.txt.
- Combined language asset size: approximately 5.3 MiB.

### Remaining work

- Review OCR license terms and provenance evidence.
- Integrate OCR initialization with fetch_models.
- Separate initialization and production runtime images.
- Remove bundled OCR weights from the production image.
- Confirm the shared model volume layout with DE and Backend.
- Confirm the approved embedding model and pinned revision.
- Lock and verify actual model download dependencies.
- Implement and test offline embedding loading.
- Verify actual embedding vector dimensions.
- Complete production startup integration and measurements.

Current asset paths and manifests are internal DS choices.
Concurrent mutation protection is not established.
Real OCR integration does not establish representative
Arabic or English recognition accuracy.

DS-T-002 remains In progress.


## DS-T-002 — Offline embedding loader checkpoint

Date: 2026-12-25.

Status: In progress.

### Implemented

- Dependency-injected offline embedding loader.
- Model identity and asset integrity verification.
- Explicit CPU, local-only and disabled remote-code options.
- Arabic, English and mixed-language startup probes.
- Startup and runtime vector dimension validation.
- Rejection of non-finite and zero vectors.
- Sanitized initialization and encoding errors.

### Verification

- 15 new embedding loader tests passed.
- 11 embedding configuration regression tests passed.
- 63 model regression tests passed.
- 12 asset integrity regression tests passed.
- Total focused verification: 101 passing test methods.
- All test containers executed with networking disabled.

### Limitations

- Encoder and model factory are synthetic test doubles.
- Real model loading and multilingual embedding quality
  have not been established.
- Offline and remote-code options require verification
  against the actual model library.
- Approved model identity, revision, license and preprocessing
  remain dependent on DE coordination.
- Production startup and retrieval integration remain pending.
- User-content processing requires the approved PII gate.

DS-T-002 remains In progress.


## DS-T-002 — Model startup integration checkpoint

Date: 2026-12-25.

Status: In progress.

### Implemented

- Model manifest and snapshot validation during startup.
- Verified Arabic and English OCR asset initialization.
- Explicit OCR readiness probe.
- Offline embedding initialization and vector validation.
- RuntimeState integration with the existing service factory.
- Health response reports the verified model slug.
- Uninitialized external dependencies remain unavailable.
- Invalid model assets and dimensions reject startup.

### Verification

- 11 model startup integration tests passed.
- 26 embedding regression tests passed.
- 6 service factory regression tests passed.
- 9 existing runtime regression tests passed.
- Production mode remains disabled.
- 100 new unit test methods implemented and passed
  across the model asset implementation phase.

### Limitations

- Startup tests use synthetic embedding and OCR probes.
- Real embedding model loading remains pending.
- Initialized models are not yet retained by the HTTP
  application lifespan or connected to analysis executors.
- Production dependency readiness is not established.
- OCR asset separation from the runtime image remains pending.
- Shared volume paths require DE and Backend coordination.

DS-T-002 remains In progress.


## DS-T-002 — External OCR runtime checkpoint

Date: 2026-12-25.

Status: In progress.

### Implemented

- Separate experimental runtime Dockerfile.
- OCR weights removed during the installation layer.
- Arabic and English assets loaded from an external volume.
- Read-only model volume and non-root runtime execution.
- Offline OCR execution without bundled language weights.

### Verification

- 10 real OCR integration tests passed.
- Arabic, English and mixed-language fixtures passed.
- Missing and corrupted model assets rejected.
- Model integrity preserved after OCR execution.
- Runtime image size: approximately 378 MB.
- OCR asset storage: approximately 5.4 MB.
- Integration suite duration: 16.029 seconds.
- Container limits: 512 MiB RAM and one CPU.
- Networking disabled.
- Package copyright evidence identifies Apache-2.0.
- Full Apache-2.0 license text preserved.

### Limitations

- The original runtime Dockerfile remains unchanged.
- Measurements are integration-test results, not production
  capacity or representative OCR accuracy benchmarks.
- Compose wiring and final volume layout remain pending.

## DS-T-002 — DE embedding candidate coordination

Date: 2026-12-25.

Candidate details communicated by Data Engineering:

- Model ID: BAAI/bge-m3.
- Revision: 5617a9f61b028005a4858fdac845db406aefb181.
- Model slug: bge-m3.
- Vector size: 1024.
- Retrieval mode: dense.
- Similarity: cosine.
- Reported license: MIT.
- Query prefix: none.
- Passage prefix: none.

The candidate is not the final approved embedding model.

DE-T-063 remains TODO.

The proposed shared configuration path is
config/embeddings.json, pending TD-AI-02 resolution.

Data Engineering owns shared configuration and candidate
license/revision verification.

Data Science owns model acquisition and offline loading.

Backend 2 owns Compose wiring and read-only volume mounts.

DS may proceed with isolated candidate integration and
measurements without publishing an approved shared config.

Final preprocessing, normalization and truncation parity
must be coordinated before retrieval integration.

DS-T-002 remains In progress.


## DS-T-002 — Real multilingual embedding checkpoint

Date: 2026-12-25.

Status: In progress.

### Candidate acquisition

- Pinned BAAI/bge-m3 revision verified.
- MIT license metadata verified.
- Thirteen candidate files acquired.
- Published LFS SHA-256 checks verified where available.
- Local integrity manifest generated.
- Offline file integrity and inventory verified.
- Candidate assets stored outside Git in a Docker volume.

### Real embedding verification

- ONNX CPU execution.
- English, Arabic, Egyptian Arabic and mixed-language inputs.
- Actual vector dimension: 1024.
- Finite, nonzero and L2-normalized vectors.
- CLS and sentence output agreement on tested samples.
- Repeated inference consistency verified.
- Initial model startup: 1.955 seconds.
- Initial mean inference latency: 141.733 ms.
- Initial peak process RSS: 1517.50 MiB.

### Compatibility

- Tokenizers 1.0.1 did not expose the required API.
- Tokenizers 0.22.2 passed six multilingual tokenization tests.
- Hugging Face Hub resolved to 1.33.0.
- Final dependency cleanup and security review remain pending.

### Resource benchmark

- One-CPU and two-CPU configurations.
- Four language groups.
- Four token lengths: 32, 128, 256 and 512.
- 160 measured inferences and 32 warm-up inferences.
- Detailed results preserved in evidence/embeddings/bge-m3-cpu-benchmark.md.
- Reproducible benchmark script added.

### Remaining work

- Integrate the real ONNX adapter into rasid-ai.
- Integrate acquisition with the official model initialization CLI.
- Establish clean, reproducible runtime dependencies.
- Complete dependency and model-loading security verification.
- Retain initialized models through the service lifecycle.
- Verify startup failure behavior using real assets.
- Complete DE preprocessing and embedding parity checks.
- Resolve shared configuration and Compose wiring.
- Run final integration and regression tests.

The candidate remains provisional.

DS-T-002 is not Complete.


## DS-T-002 — Real adapter integration checkpoint

Date: 2026-12-25.

Status: In progress.

- Real BGE-M3 ONNX CPU adapter implemented.
- CLS pooling and L2 normalization implemented.
- External tensor paths and ranges validated.
- Remote model loading and remote code rejected.
- Eighteen focused adapter tests passed.
- Real multilingual adapter integration passed.
- Verified initialization completed in 17.98 seconds.
- Arabic, English, Egyptian Arabic and mixed inputs verified.
- Actual vector dimension confirmed as 1024.
- Repeated inference consistency verified.
- Combined model runtime image built.
- Runtime dependency lock reproduced successfully.
- Non-root offline runtime verification passed.

### Remaining work

- Integrate the initialized models with the service lifecycle.
- Verify real embedding and OCR startup together.
- Integrate official model initialization commands.
- Complete dependency security review.
- Complete failure-path and full regression verification.
- Confirm DE parity and shared configuration approval.
- Complete Backend Compose coordination.

The model, token limit and CPU settings remain provisional.

DS-T-002 is not Complete.


## DS-T-002 — Real model lifecycle checkpoint

Date: 2026-12-25.

Status: In progress.

- Real model application factory implemented.
- Initialized models retained during application lifespan.
- Model references cleared during application shutdown.
- Existing application factory compatibility preserved.
- Forty-three focused lifecycle and regression tests passed.
- Real BGE-M3 and bilingual OCR assets initialized together.
- Actual embedding dimension verified as 1024.
- English inference: 178.36 ms.
- Arabic inference: 171.96 ms.
- Egyptian Arabic inference: 197.80 ms.
- Mixed-language inference: 172.94 ms.
- Peak process RSS: 1555.64 MiB.
- Peak container memory: 1638318080 bytes.
- No OOM events recorded.
- Repeated inference consistency verified.
- Four real startup rejection scenarios passed.
- Offline, non-root and read-only execution verified.

### Limitations

- Candidate application tested through internal ASGI transport.
- OCR language discovery is not an OCR accuracy measurement.
- Production analysis routes are not wired to this model factory.
- Candidate configuration is not the approved shared configuration.
- Dependency security review remains pending.
- Model initialization CLI and Compose integration remain pending.

DS-T-002 is not Complete.


## DS-T-002 — Unified model initialization checkpoint

Date: 2026-12-25.

Status: In progress.

- Unified fetch_models CLI implemented.
- Existing metadata and download modes preserved.
- Offline verification mode added.
- Optional bilingual OCR initialization added.
- Dedicated non-root initialization image built.
- Thirty-nine focused tests passed.
- Fresh pinned BGE-M3 acquisition completed.
- All thirteen embedding files verified.
- Arabic and English OCR assets verified.
- Offline idempotent initialization passed.
- Read-only runtime asset verification passed.
- Runtime asset modification attempts rejected.
- Total model assets: 2295327473 bytes.
- Initialization image: 553175681 bytes.
- No Hugging Face authentication token required.

### Remaining requirements

- Real HTTP service startup verification.
- Dependency and asset security review.
- Full regression testing.
- DE shared model configuration approval.
- Backend Compose integration.
- Final handoff and acceptance.

The candidate manifest is not an approved shared configuration.
DS-T-002 remains In progress.


## DS-T-002 — Real HTTP startup checkpoint

Date: 2026-12-25.

Status: In progress.

- Explicit candidate Uvicorn application factory implemented.
- Real HTTP service startup verified.
- Readiness wait: 19.064 seconds.
- Twenty HTTP health requests passed.
- Request ID propagation verified.
- Active model: bge-m3.
- Health status: degraded.
- Median health latency: 2.344 ms.
- Maximum health latency: 13.428 ms.
- Peak container memory: 2346807296 bytes.
- No OOM events recorded.
- No external network traffic recorded.
- Documentation endpoints disabled.
- Graceful application shutdown verified.
- SIGTERM exit code 143 accepted after shutdown log verification.
- Invalid vector dimension rejected during real service startup.

### Limitations

- Candidate entrypoint exposes health functionality only.
- HTTP verification uses container-local loopback.
- Analysis routes are not wired to the real model factory.
- Production concurrency and capacity remain unverified.
- DE approval and Backend Compose integration remain pending.
- Dependency security review remains pending.

DS-T-002 remains In progress.

### DS-T-002 — Dependency Security Assessment

- Scanner: pip-audit 2.10.1.
- Finding: CVE-2026-137940 in Pillow 13.0.0.
- No fixed version was reported by the scanner.
- No newer Pillow release was available during inspection.
- No direct ImageMath usage was found in reviewed application code.
- Image admission restricts formats to JPEG, PNG and WebP.
- Signature checks and decoder format restrictions are enforced.
- Images are converted to RGB before local bilingual OCR.
- Added explicit TIFF rejection coverage for eight scenarios.
- All 16 image validation test methods passed.
- Preliminary assessment: no reachable vulnerable operation identified
  in the reviewed image-processing paths.
- The vulnerability remains unresolved at dependency level.
- No scanner finding was suppressed.
- Residual risk acceptance and upstream remediation remain pending.
- OS package auditing and full regression remain pending.

### DS-T-002 - Final Model and Security Verification

- Real BGE-M3 inference verified offline.
- English, Arabic, Egyptian Arabic and mixed-language inputs passed.
- Embedding dimension: 1024.
- Startup: 19.307 seconds before OS remediation.
- Peak RSS: 1552.16 MiB before OS remediation.
- Main CI: 1075 tests, 1062 passed, 13 skipped.
- Real OCR integration: 10/10 passed before OS remediation.
- Shared PII contract cases: 56/56 passed.
- Asset integrity and concurrent initialization hardened.
- Oversized and invalid embedding inputs rejected.
- Runtime OS findings reduced from 106 to 95.
- Initializer OS findings reduced from 64 to 53.
- Runtime scan reports no available fixes for remaining findings.
- CVE-2026-6653 in libxml2 remains unresolved.
- CVE-2026-137940 in Pillow remains unresolved.
- Post-remediation model and focused security checks passed.
- OS package upgrades are repository-time dependent.
- Security findings have not been suppressed.
- Residual security risks require review and explicit acceptance.
- Shared embedding configuration and Backend Compose approval remain pending.
- Production service integration and final acceptance remain pending.

Status: In progress - candidate implementation verified; closure pending.

### DS-T-002 - Secret Scan False Positive Review

- Gitleaks reported three generic-api-key findings.
- All three values were independently verified as SHA-256 file checksums.
- Findings correspond to pinned tokenizer assets.
- Exact finding fingerprints are recorded in .gitleaksignore.
- No global rule or file-level exclusion was introduced.
- Shared security configuration changes require reviewer approval.
- CI confirmation remains pending.

### DS-T-002 - Unified Local Model Runtime

- Local model startup integrated with the HTTP application lifecycle.
- Existing offline runtime modes preserved.
- Added local-model-integration and local-model-bilingual-draft modes.
- All four established HTTP routes remain registered.
- Real BGE-M3 multilingual inference verified.
- Startup failure and vector mismatch regression tests added.
- Model references cleared on application shutdown.
- Real OCR regression executed against the updated model runtime image.
- Secret scan passed after verified checksum fingerprint exclusions.
- Health remains degraded while external dependencies are unavailable.
- Bilingual contract approved for integration, not primary activation.
- External providers and production retrieval remain disabled.
- Shared configuration, Compose integration and security acceptance pending.

Status: In progress - local runtime integration implemented.

### DS-T-002 - Backend Review and Resource Handoff

Backend review permits merging PR #144 with passing CI using
Create a merge commit. Exact Gitleaks exceptions are approved.

Combined resource verification:

- 24/24 workload pairs completed.
- Memory limit: 3072 MiB.
- Peak memory: 1766.59 MiB.
- Memory headroom: 1305.41 MiB.
- Startup: 12.732 seconds.
- Maximum combined latency: 6826.27 ms.
- OOM events and kills: zero.
- OCR exact matches: 18/24.
- Initial Arabic empty-output failure reproduced independently.
- Egyptian Arabic transcription limitations remain documented.

Backend integration instructions are recorded in
integration/DS-T-002_BACKEND_HANDOFF.md.

Residual security risks are accepted for development and
integration only, subject to G9 production review.

DS-T-002 remains In progress pending DE approval,
shared configuration and Backend Compose integration.

### DS-T-014 Multilingual OCR Evaluation Checkpoint — Historical

- Status: In Progress.
- Three synthetic multilingual datasets evaluated.
- Configuration, preprocessing, and language isolation experiments completed.
- Pinned tessdata_best candidate downloaded and verified.
- Baseline exact matches: 129/240.
- Candidate exact matches: 143/240.
- Empty outputs: 32/240 for both models.
- Focused OCR regression: 10/10 passed for each model.
- Container memory peaks: 100.96 MiB and 141.72 MiB.
- No OOM events recorded.
- Current runtime model configuration retained.
- Candidate promotion requires further validation and H-06 approval.
- Report: `benchmarks/DS-T-014_OCR_EVALUATION_REPORT.md`.
- Earlier evaluation checkpoint: `ea6a7fe`.
- Formal task closure remains pending.

### DS-T-014 — Interim Unicode Privacy Checkpoint — Historical

Status: In Progress — cross-track acceptance pending.

Completed:

- Corrected multilingual OCR experiments and fallback evaluation.
- Retained the baseline OCR configuration as the proposed choice.
- Added interim protection for all 22 Backend-listed Unicode marks.
- Verified 45 targeted privacy test methods.
- Verified 68 additional component regression test methods.
- PR #145: all four CI checks passed at commit 92ce44d.

Implementation commits:

- 1273d41: corrected OCR experiment isolation.
- 04d9a5b: initial OCR privacy restriction.
- 92ce44d: extended Unicode privacy protection.

Remaining acceptance requirements:

- DE approval and shared patternsVersion 1.2.0 delivery.
- BD-95 / CHG and X-13 authorization.
- Python/.NET parity and DS integration of the approved policy.
- Representative OCR quality evaluation.
- Target Compose/VPS resource and integration validation.
- Final H-01 and H-06 acceptance.

The interim restriction does not establish complete PII detection
or production privacy compliance. Existing component regressions
do not prove Unicode-specific enforcement at every external boundary.

Historical checkpoint: DS-T-014 and H-01 were open.

### DS-T-014 — Representative synthetic evaluation checkpoint — Historical

- Completed 100 additional OCR operations.
- Evaluated English, Arabic, Egyptian Arabic and mixed text.
- Exact text matches: 49/80.
- Numeric exact matches: 40/48.
- URL exact matches: 16/16.
- False readings: 1/20 negative controls.
- Unicode-affected outputs: 27/80.
- All 20 mixed-language outputs contained blocked marks.
- Execution errors and OOM events: zero.
- Evaluation evidence and limitations documented.
- No runtime model or configuration changes.
- Further exploratory tuning deferred.

Status: In Progress.

Remaining acceptance dependencies:

- Authorized real-world evaluation data and thresholds.
- Approved shared PII normalization and integration.
- Python/.NET parity.
- Target deployment verification.
- Formal H-01 and H-06 acceptance.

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

Historical status at this checkpoint: DS-T-014 was In Progress.

### DS-T-002 Final Closure Verification — 2026-12-26

- Shared DE embedding configuration verified.
- Real BGE-M3 and Arabic/English OCR assets initialized.
- Offline asset integrity verification passed.
- Read-only runtime integration passed.
- Health endpoint reported activeModel: bge-m3.
- Six negative startup scenarios rejected.
- Full DS regression: 1110/1110 passed.
- Final closure report and evidence recorded.
- Technical verification completed.
- Formal closure pending PR review, CI and merge.
- G9 and production security deferrals remain open.

Reference: closure-reports/DS-T-002_FINAL_CLOSURE_REPORT.md.

### BD-95 RLM Follow-up Checkpoint — 2026-12-26

- Implementation and local regression completed.
- 1143/1143 DS test methods passed.
- 7/7 dedicated RLM test methods passed.
- 36 full-pipeline scenarios passed across four language groups.
- Shared PII parity: 68/68 passed.
- PR #163 integration CI and formal X-13 approval pending.
- No merge or formal DS task closure authorized.
- Percent-encoded URLs and redirect privacy remain open.


## Backend-requested Unicode link boundary correction

Date: 2026-12-27
Related PR: #163

Backend requested extending the previous RLM-only
correction to all 22 shared blocked Unicode marks.

Implementation:

- Reuse the existing BLOCKED_MARKS definition.
- Remove blocked marks only from the trailing boundary
  of locally extracted URLs.
- Preserve internal marks for fail-closed rejection.
- Preserve direct URL input protection.
- Preserve clean URLs and existing API contracts.
- Verify DS/DE Unicode mark-set parity.
- Explicitly cover U+200E and U+2069.
- Cover mixed trailing-mark sequences.

Local locked Linux verification:

- Full DS regression: 1161/1161 passed.
- Shared PII parity: 68/68 passed.
- Real local OCR integration: 10/10 passed.
- Dependency consistency: passed.
- Adjacent-mark pipeline: 528/528 scenarios.
- Internal-mark pipeline: 264/264 scenarios.
- Network boundary: 110/110 scenarios.
- Total expanded scenarios: 902/902.

The suite includes eight new boundary test methods,
three new expanded pipeline test methods and seven
inherited regression test executions.

External provider and network boundaries use mocks.
The results do not establish production readiness.

Known PII gaps are consolidated in
security/H01_KNOWN_PII_GAPS.md.

Backend communicated X-13 approval across Backend,
Data Engineering and Data Science, with formal
recording planned in v1.2.5.

The updated implementation remains subject to
Backend review and GitHub CI on the new commit.

H-01, percent-encoded URL privacy and redirect
privacy remain open.

No merge or formal task closure is recorded here.

### DS-T-002 — Final Cross-Track Closure Approval

Date: 2026-12-27

DE (Ali), 2026-12-27: BAAI/bge-m3, revision
5617a9f61b028005a4858fdac845db406aefb181, MIT license, confirmed for
initial integration only. Baseline: 1024 dimensions, dense retrieval,
cosine distance. This is not production approval or model promotion.

Backend (Mohamed), 2026-12-27: the remaining recorded dependency and OS
security findings are accepted for development and integration only.
This is not production security acceptance.

- Manual CI evidence: Accepted by Backend.
- Reviewed CI commit: 7a313a5ceb34f6e075a0b199dd270e251e09125b.
- Official CI run: 52040778618.
- Full DS regression: 1161/1161 passed.
- Shared PII integration: 68/68 passed.
- Real local OCR tests: 10/10 passed.
- Offline failure-detection checks: 3/3 passed.
- Upstream synchronization: Backend-only changes verified.
- Authorized merge method: merge commit.
- Formal closure effective upon merge of PR #164.
- G9, production security, final model promotion, cross-encoder
  parity and production readiness remain open.

Reference: closure-reports/DS-T-002_FINAL_CLOSURE_REPORT.md.

### DS-T-002 — Official Closure Confirmation

Date: 2026-12-27

- Task status: Complete.
- Closure PR: #164.
- PR state: MERGED.
- Merge method: merge commit.
- Merge commit: 89c4a6e2332cf407595dff2e28692e26ce901b20.
- Backend approval: Confirmed.
- Data Engineering approval: Confirmed.
- Manual CI evidence: Accepted.
- Task register synchronized with the official closure decision.

Earlier DS-T-002 checkpoints are retained as historical evidence.
Their previous status statements do not supersede this final
closure confirmation.

G9, production security acceptance, final model promotion,
cross-encoder parity and production readiness remain open.

No other task status is changed by this correction.

### DS-T-003 Final Closure Verification — 2026-12-26

- Original implementation merged in PR #139.
- Logging tests: 9/9 passed.
- Observability tests: 7/7 passed.
- Shared PII tests: 12/12 passed.
- Shared PII contract cases: 56/56 passed.
- Full DS regression: 1110/1110 passed.
- BD-30 v1 monitoring decision retained.
- Production monitoring verification deferred to DS-T-019.
- Production dependency logging deferred to DS-T-019.
- Written closure exception recorded for reviewer confirmation.
- DS-T-002 technical verification completed; PR #164 open.
- BD-95 patternsVersion 1.2.0 integration remains separate.
- Technical baseline verified.
- Formal closure pending dependency confirmation, CI and merge.

Reference: closure-reports/DS-T-003_FINAL_CLOSURE_REPORT.md.


### DS-T-003 Updated Closure Verification — 2026-12-27

- Closure PR: #165.
- Original implementation PR #139: merged.
- DS-T-002 official closure PR #164: merged.
- DS-T-002 task register correction PR #180: merged.
- DS-T-002 dependency condition: satisfied.
- Dependency closure exception: no longer required.
- Latest CI-verified commit: `fd1ef1d359a1628d036ba0f57f6c427b198d4b8a`.
- Official manual CI run: https://github.com/Ali-Ahmed-Farag/Rasid/actions/runs/52159709991
- Official CI conclusion: success.
- Targeted logging tests: 9/9 passed.
- Targeted observability tests: 7/7 passed.
- Total targeted DS-T-003 tests: 16/16 passed.
- Full regression: 1148 passed, 13 skipped, 0 failed.
- Regression duration: 112.073 seconds.
- Skipped tests: 13 ONNX-dependent BGE-M3 tests.
- Shared PII version: 1.2.0.
- Shared PII contract cases: 68/68 passed.
- Offline failure-detection checks: 3/3 passed.
- OQ-33 / BD-30 v1 monitoring agreement retained.
- Production monitoring verification: deferred to DS-T-019.
- Production dependency logging: deferred to DS-T-019.
- Technical baseline verification: complete.
- Formal closure: pending reviewer acceptance and merge.

The previous closure checkpoint is retained as historical
evidence. Its pending DS-T-002 and BD-95 statements are
superseded by the merged PRs recorded above.

No other task status or cross-track decision is changed.

Reference: closure-reports/DS-T-003_FINAL_CLOSURE_REPORT.md.


### DS-T-003 — Official Closure Authorization

- Approval date: 2026-12-27.
- Approver: Backend (Mohamed).
- Manual CI evidence: Approved.
- CI run: 52159709991.
- CI-tested commit: fd1ef1d359a1628d036ba0f57f6c427b198d4b8a.
- Targeted DS-T-003 tests: 16/16 passed.
- Regression: 1148 passed, 13 skipped, 0 failed.
- DS-T-002 dependency: Satisfied.
- Formal DS-T-003 closure: Approved.
- Closure PR: #165.
- Authorized merge method: Merge commit.
- Task status: Complete, effective upon merge.

The thirteen skipped ONNX-dependent tests remain a
documented coverage limitation.

Required production follow-up: execute the ONNX graph
security and vector validation tests in an environment
with the required dependencies before any production
approval.

Production monitoring verification and production
dependency logging remain assigned to DS-T-019.

Earlier pending closure statements are historical and
are superseded by this authorization upon merge.

H-01, X-12 and production readiness remain outside
this closure.

No other task status or cross-track decision is changed.

Reference: closure-reports/DS-T-003_FINAL_CLOSURE_REPORT.md.

## DS-T-004 — Historical Acceptance Verification (v1.1.0)

- Date: 2026-12-26.
- Current main regression: 1110/1110 passed.
- Shared PII v1.1.0: 56/56 passed.
- Separate BD-95 v1.2.0 regression: 1143/1143 passed.
- Separate BD-95 shared cases: 68/68 passed.
- Technical verification completed.
- Formal H-01, X-13 and dependency acceptance remain pending.
- Closure review: closure-reports/DS-T-004_CLOSURE_REVIEW.md.
- Evidence: evidence/closure/ds-t-004-closure-summary.txt.
- Production readiness is not claimed.

### DS-T-004 Updated Closure Verification — 2026-12-27 (pre-approval)

Verification date: 2026-12-27.
Closure PR: #166.
Official Data Science CI run: 52161826294.
Tested commit: 156c6348fe26c8feebc17186366a5d301cffc293.
Synchronized main: 2b317caefa44c7531347b3d45364ef3851ab9592.

### Dependencies and shared contract

- DS-T-002: Complete.
- DS-T-003: Complete.
- DE-T-050: Complete.
- Shared PII patternsVersion: 1.2.0.
- BD-95: Merged through PR #163.
- X-13: Approved on 2026-12-26 by Backend, DE and DS.
- Historical Python/.NET parity: 68/68 shared cases.
- No new shared contract or implementation changes.

### Latest official CI evidence

- Regression tests executed: 1161.
- Passed: 1148.
- Skipped: 13.
- Failures: 0.
- Errors: 0.
- Real OCR tests: 10/10 passed.
- Shared PII contract cases: 68/68 passed.
- Official CI conclusion: SUCCESS.

The thirteen skipped BGE-M3 ONNX-dependent tests remain
a documented coverage limitation. ONNX graph security
and vector validation must be executed with the required
dependencies before any production approval.

Historical Python/.NET parity evidence is retained.
No new .NET parity execution is claimed by this DS CI run.

### BD-95 privacy finding reconciliation

The following historical findings are addressed within
the approved BD-95 detection-only normalization scope:

- DS-21: embedded U+200B zero-width space.
- DS-T-014 finding: embedded U+200E/U+200F LRM/RLM.

This reconciliation applies to the specific findings,
not to formal completion of the entire DS-T-014 task.

The approved shared normalization covers the defined
22-code-point set. It does not establish complete Unicode
or PII detection coverage.

Historical v1.1.0 findings and proposed dispositions
remain preserved for traceability.

### Remaining privacy limitations

The following findings remain subject to authorized
remediation or disposition review:

- DS-03: parenthesised phone formats.
- DS-04: hyphenated phone formats.
- DS-05: dotted phone formats.
- DS-07: Unicode email local parts.
- DS-08: OTP detection.
- DS-09: Arabic verification codes.
- DS-10: CVV detection.
- DS-11: PIN detection.
- DS-15: unlabeled national IDs.
- DS-16: alphanumeric passport identifiers.
- DS-18: unlabeled payment cards.
- DS-22: multiline OCR-sensitive content.

No remaining disposition is approved by this document.

Percent-encoded URL privacy and redirect destination
privacy remain unresolved under H-01/H-05.

Affected content must not be sent to external providers
until the relevant remediation or authorized policy is
established.

The restriction is an operational requirement, not a
claim that every affected input is automatically detected
or blocked by the current implementation.

Successful PII Gate execution does not establish
complete PII detection.

### Closure and acceptance boundaries

The current evidence is submitted for technical closure
review of the DS-T-004 v1 implementation.

Required review:

1. Backend acceptance of the official manual CI evidence.
2. DE confirmation of shared PII v1.2.0 and the BD-95
   finding reconciliation.
3. Authorized decision on whether DS-T-004 technical
   closure may proceed while formal H-01 acceptance and
   remaining privacy dispositions stay open.
4. Explicit authorization before merging PR #166.

Formal H-01 acceptance: PENDING.
Remaining privacy dispositions: PENDING.
External provider activation authorization: NOT GRANTED.
X-12: Not closed by this review.
Production readiness: NOT ESTABLISHED.
DS-T-004 formal closure: PENDING.

## DS-T-004 Final Authorized Technical Closure

Decision date: 2026-12-27.
Closure PR: #166.

Final task status upon merge:
Complete (v1 technical), H-01 Pending.

### Backend approval — Mohamed

Backend approved official manual CI run 52161826294,
executed on commit
156c6348fe26c8feebc17186366a5d301cffc293.

The thirteen ONNX-dependent skipped tests remain a
documented coverage limitation. They must be addressed
before any production approval.

Backend approved DS-T-004 v1 technical closure and
authorized merging PR #166 using a merge commit after
the requested documentation conditions are satisfied.

Formal H-01 acceptance, remaining privacy dispositions,
percent-encoded URL privacy and redirect privacy remain open.

### Data Engineering approval — Ali

DE confirmed Shared PII patternsVersion 1.2.0 as the
approved baseline for current integration.

- Shared contract verification: 68/68 PASS.
- Historical Python/.NET parity: 68/68 PASS.
- DS-21 (U+200B): resolved within approved BD-95 scope.
- DS-T-014 LRM/RLM finding: resolved within approved BD-95 scope.
- The entire DS-T-014 task is not closed by this decision.
- The remaining twelve privacy findings stay open until
  authorized remediation or dispositions are established.
- No additional DE deliverables are required specifically
  for DS-T-004 v1 technical closure.

### OQ-06 — Backend decision

OQ-06: definition and status unverified; no recorded decision found.
By Backend decision (Mohamed, 2026-12-27), it does not hold DS-T-004 v1
technical closure. It remains open and must be identified and reviewed
with H-01 before any External Provider activation.

### Approved verification evidence

- Official DS CI run: 52161826294.
- Tested commit: 156c6348fe26c8feebc17186366a5d301cffc293.
- Regression methods: 1161 total.
- Passed: 1148.
- Skipped: 13.
- Failures: 0.
- Errors: 0.
- Real OCR tests: 10/10 PASS.
- Shared PII cases: 68/68 PASS.
- CI conclusion: SUCCESS.
- Manual CI evidence: APPROVED by Backend.

No new implementation changes or Python/.NET parity
execution are claimed by this documentation update.

### Related integration decisions

- DE-T-050 shared PII deliverables.
- PR #61: original DS-T-004 implementation.
- PR #93, PR #96 and PR #110: related integration evidence.
- PR #163: approved BD-95 integration.
- X-13: approved on 2026-12-26.

DE deliverable sufficiency is confirmed specifically for
DS-T-004 technical closure, not as an independent declaration
of formal DE-T-050 task completion.

### Shared PII artifact references

- `data-engineering/contracts/pii/cases.json`
- `data-engineering/contracts/pii/patterns.json`
- `data-engineering/pii-cases`
- `data-engineering/pii/__init__.py`
- `data-engineering/pii/__main__.py`
- `data-engineering/pii/cli.py`
- `data-engineering/pii/dialect.py`
- `data-engineering/pii/engine.py`
- `data-engineering/pii/loader.py`
- `data-engineering/pii/normalize.py`

### Historical evidence and supersession

The earlier v1.1.0 baseline, 56 shared cases,
1110-method regression, interim Unicode guards and
pre-merge BD-95 verification are historical evidence.

Earlier statements about pending X-13 approval,
missing DE artifacts, pending DS-T-002 acceptance
and pending DS-T-004 reviewer approval are superseded
by subsequent merged evidence and recorded decisions.

The current integration baseline is Shared PII v1.2.0.

Historical results remain preserved for traceability.

### Explicit exclusions and open follow-up

- Formal H-01 acceptance: PENDING.
- OQ-06: OPEN; definition and status unverified.
- Remaining twelve privacy findings: OPEN.
- Percent-encoded URL privacy: OPEN.
- Redirect privacy: OPEN.
- X-12: not closed by this decision.
- External Provider activation: NOT AUTHORIZED.
- Production readiness: NOT ESTABLISHED.
- Remaining PII risk acceptance: NOT GRANTED.

Affected percent-encoded URL content and redirect
destinations must not be sent to external providers
until the relevant remediation or authorized policy
is established.

This is an operational restriction, not a claim that
every affected input is automatically detected or blocked.

Technical closure does not establish complete PII
detection, production security or formal H-01 acceptance.

Closure becomes effective upon merging PR #166.

## DS-T-014 — Final Technical Acceptance Verification — Historical

- Date: 2026-12-26.
- Real OCR integration: 10/10 passed.
- H-06 boundaries: 18/18 passed.
- Image tests: 40/40 passed.
- Short OCR: 19/19 passed.
- OCR assets and resources: 35/35 passed.
- Full DS regression: 1110/1110 passed.
- Historical representative OCR evidence verified.
- Separate BD-95 affected OCR evidence: 27/27 passed.
- Current baseline retained provisionally.
- Technical verification completed.
- Formal acceptance conditions remain open.
- Historical status at this checkpoint: DS-T-014 was In Progress.
- Reference: closure-reports/DS-T-014_CLOSURE_REVIEW.md.


## DS-T-014 — Final v1 technical closure

- Date: 2026-12-30.
- Status: Complete (v1 technical).
- PR: #167.
- Backend approval: Mohamed, Backend 1 and Backend 2.
- OQ-03: BD-40 values accepted by Backend and DS for v1.
- OQ-09: development and integration licensing accepted.
- OQ-41: resolved through BD-28.
- Shared PII: 1.2.0.
- Real OCR integration: 10/10 passed.
- Local synchronized regression: 1148 passed, 13 skipped.
- Formal H-01: Pending.
- Formal H-06: Pending Flutter acceptance, blocks production.
- UX accuracy warning: Pending.
- Real screenshot evaluation and quality thresholds: Pending.
- Production licensing and redistribution: Pending.
- Target deployment verification: G9 / DS-T-019.

Earlier DS-T-014 status records are historical.

See closure-reports/DS-T-014_CLOSURE_REVIEW.md for the complete decision,
privacy limitations, quality evidence and follow-ups.

No Production Readiness approval is implied.

## DS-T-005 and DS-T-006 — Technical Acceptance Verification — Historical

- Date: 2026-12-26.
- Source: 5e47b829beeba7e5699212fce4c1c34edf42c75d.
- Original implementation PRs #62 and #63 are merged.
- Safe fetch and URL security group: 76/76 passed.
- Response and source contract group: 90/90 passed.
- Related privacy and link group: 98/98 passed.
- Combined focused regression: 264/264 passed.
- Full DS regression: 1110/1110 passed.
- No failures, errors or skips.
- H-05 operational and deployment acceptance remains pending.
- X-12, provenance and semantic support remain pending.
- Both tasks remain In Progress.
- References: closure-reports/DS-T-005_ACCEPTANCE_REVIEW.md and closure-reports/DS-T-006_ACCEPTANCE_REVIEW.md.

## DS-T-005 and DS-T-006 — Final Authorized v1 Technical Closure

Decision date: 2026-12-30.
Closure PR: #169.

Final status upon successful review and merge:

- DS-T-005: Complete (v1 technical).
- DS-T-006: Complete (v1 technical).

### Backend decision

Mohamed approved DS-T-005 technical closure.

For DS-T-006, Backend approved the contract amendment
subject to numbered registration under the frozen baseline.
CHG-11 registration satisfies that documentation condition.

B1/X-12 and real Retrieval/Agent integration remain open.

### Data Engineering decision

Ali Ahmed Farag approved both tasks for Complete
(v1 technical) in PR #169 on 2026-12-30.

DE confirmed that no additional DE-specific technical
requirement blocks either scoped closure.

DE confirmed compatibility with the completed DE-T-060
implementation and agreed C-DE-14 boundaries, and recorded
no objection to CHG-11.

### DS-T-005 operational ownership

- Data Science: fetcher implementation, security fixtures
  and application-level behavior.
- Backend 2 and Infrastructure: target deployment outbound
  network and egress restrictions and their verification.
- Applicable project owners: operational policy acceptance.

Before real network fetching is enabled, evidence must cover:

- Target-environment DNS and outbound restrictions.
- Proxy and egress configuration.
- Redirect and destination revalidation.
- Operational timeout and resource limits.
- Applicable privacy decisions.

Real network fetching must remain disabled in development,
integration, preview and production until the applicable
controls are implemented and verified.

This is an operational restriction, not evidence that
target-environment enforcement has already been verified.

H-05 and TD-SP-02 remain open.

### DS-T-006 source-governance boundaries

- Public Source objects contain only type, title and url.
- UserReports uses the approved fixed title and a null URL.
- Internal Qdrant/evidence identifiers and private report
  content must not be exposed in public sources.
- The DE Qdrant payload contract and Point identity remain
  separate and unchanged by CHG-11.
- Source approval remains fail-closed.

Per-source provenance, licensing, attribution and display
permission remain mandatory.

URL validity and synthetic approval callbacks do not
establish source rights.

Actual governed-source artifacts and rights/display
evidence are required before real sources are admitted
or displayed.

Real DE cleaning and real Retrieval/Agent integration
remain separate follow-ups.

### Historical verification

The earlier 1110-test regression and subsequent 382-test
focused regression remain historical evidence.

Official DS CI run 52669663973 on revision
7940867298a1ee654ee36f891759526e7bf96602 recorded:

- Main suite: 1165 tests.
- Passed: 1152.
- Skipped: 13.
- Real OCR: 10/10 passed.
- CI conclusion: SUCCESS.

The 13 ONNX-dependent skipped tests remain a coverage
limitation requiring follow-up before production acceptance.

Final synchronized-head CI evidence must be verified
separately before merging PR #169.

### Open obligations and exclusions

- H-01: Open.
- H-04: Open.
- H-05: Open.
- TD-SP-02: Open.
- X-12: Open.
- B1 decisions: Provisional.
- Source governance: Open.
- Real DE cleaning: Follow-up.
- Real Retrieval/Agent integration: Follow-up.
- Semantic evidence support: Follow-up.
- Percent-encoded URL and redirect privacy: Open.
- External provider activation: Not authorized.
- Production Readiness: Not established.

Earlier DS-T-005 and DS-T-006 In Progress records are
historical checkpoints and are superseded for scoped
v1 technical status by this authorized closure record.

Technical closure becomes effective upon merging PR #169
after successful final-head CI and reviewer confirmation.

Merge method: Merge Commit.



## DS-T-007 — Real Embedding Compatibility Verification (historical)

- Date: 2026-12-26.
- Focused retrieval-related regression: 101/101 passed.
- DE candidate configuration tests: 15/15 passed.
- Actual pinned model assets verified offline.
- Shared DE/DS configuration compatibility verified.
- Real multilingual inference: 4/4 passed.
- Retrieval vector validation: 4/4 passed.
- Repeated inference: 4/4 passed.
- Tokenizer boundary verification: 4/4 passed.
- Shared configuration unchanged.
- Real Qdrant integration remains pending.
- Independent DE encoder parity remains pending.
- DS-T-007 remains In Progress.
- Reference: closure-reports/DS-T-007_INTEGRATION_REVIEW.md.


## DS-T-007 — Backend technical approval (historical)

- Date: 2026-12-30.
- Backend reviewer: Mohamed.
- Backend technical closure: APPROVED.
- Qdrant protocol: REST.
- Internal network: net-kb.
- Qdrant port: 6333.
- Endpoint: RASID_QDRANT_URL.
- Credential: RASID_QDRANT_API_KEY.
- Retrieval access: read-only.
- Write operations: pipelines and kb-init only.
- Startup: healthy Qdrant and successful kb-init and models-init.
- Actual Qdrant client: not implemented, assigned to DS-T-019.
- prepare() startup wiring: not implemented, assigned to DS-T-019.
- Compose and deployment verification: G9 / DS-T-019.
- Real Qdrant integration: deferred.
- Independent encoder parity: pending.
- DE payload and claims_current confirmation: pending.
- Final status: In Progress pending consolidated closure.

Reference: closure-reports/DS-T-007_INTEGRATION_REVIEW.md.

No final model promotion, H-04 approval, parity acceptance
or production readiness is implied.

## DS-T-007 — Published DE contract verification (historical)

- Date: 2026-12-30.
- Published DE-T-060 schema compatibility: 46/46 passed.
- Focused regression: 124 passed, 13 ONNX-dependent skips.
- Shared embedding identity and vector dimension 1024: PASS.
- Dependency consistency: PASS.
- Backend technical approval retained.
- DE confirmation and final technical closure remain pending.
- Real Qdrant integration, encoder parity, H-04 and production
  readiness remain open.
- Reference: closure-reports/DS-T-007_INTEGRATION_REVIEW.md.
- Task status: In progress.

## DS-T-007 — Final technical closure

Date: 2026-12-30
Status: Complete (v1 technical)

This record supersedes earlier pending component acceptance
statements. Historical evidence remains preserved.

### Approvals

- Backend (Mohamed): APPROVED.
- Data Engineering (Ali): APPROVED.
- Scope: original v1 Retriever component acceptance criteria.

### Verified evidence

- Published C-DE-14 schema compatibility: 46/46 PASS.
- Focused regression: 124 PASS, 13 ONNX-dependent skips.
- Historical multilingual inference: 4/4 PASS.
- Data Science CI run 52705065158: SUCCESS on 7f69d54.
- BGE-M3 baseline: 1024 dimensions, dense cosine retrieval.

### Accepted boundaries

- Nine-field payload with closed enums and no additional fields.
- DE retains semantic timestamp and defensive URL/IP validation.
- Internal point identity remains separate from public Sources.
- claims_current is the fixed read-only retrieval alias.
- DS has no collection, alias mutation or write permissions.
- DE owns alias lifecycle and promotion.
- kb-init creates absent resources without moving existing aliases.

### Open follow-ups

- DS-T-019: actual Qdrant REST client, prepare() startup wiring
  and real Qdrant integration.
- G9: network, credentials, permissions and deployment verification.
- Search configuration, score interpretation, threshold calibration,
  filter whitelist, operators, compound/null/date semantics,
  ordering, tie behavior and deterministic result deduplication.
- Default limits and timeout budgets, if adopted.
- Independent DE encoder numerical parity.
- ONNX-dependent coverage for the 13 skipped tests.
- Existing OQ and AGR decisions retain their recorded status.

### Exclusions

H-01, H-04, G9, X-12, privacy, source governance, provenance,
licensing, attribution, display permission, final model promotion,
encoder parity and Production Readiness remain outside this closure.
External-provider activation remains unauthorized.


## DS-T-008 and DS-T-009 — Technical Acceptance Verification — Historical

- Date: 2026-12-26.
- Source: 5e47b829beeba7e5699212fce4c1c34edf42c75d.
- Original implementation PRs #65, #66 and #72 are merged.
- LLM and provider boundaries: 46/46 passed.
- Message analysis and prompts: 68/68 passed.
- Shared privacy and Unicode: 32/32 passed.
- Multilingual and bilingual components: 97/97 passed.
- Combined focused regression: 243/243 passed.
- Shared PII v1.1.0 contract: 56/56 passed.
- Dependency consistency passed.
- No failures, errors or skips.
- Previous full regression on identical source: 1110/1110.
- Provider selection, H-01, X-12 and applicable X-13 acceptance remain pending.
- Real provider wiring and multilingual semantic evaluation remain pending.
- Both tasks remain In Progress.
- References: closure-reports/DS-T-008_ACCEPTANCE_REVIEW.md and closure-reports/DS-T-009_ACCEPTANCE_REVIEW.md.


## DS-T-008 and DS-T-009 — Backend decision update (historical)

- Date: 2026-12-30.
- Reviewer: Mohamed — Backend.
- PR: #170.
- Current Shared PII baseline: 1.2.0.
- Earlier Shared PII 1.1.0 evidence is historical.

### DS-T-008 — LLM Adapter

- Backend technical closure: APPROVED.
- BD-32 remains the provisional token budget reference.
- Initial budget: 6000 combined input and output tokens.
- Credentials: environment secrets only.
- Provider, model, TD-SP-03 and tokenizer integration deferred.
- No external provider activation.
- Consolidated PR closure pending remaining dependencies.

### DS-T-009 — Message Analyzer

- Backend technical closure: CONDITIONAL.
- Required dependency: DS-T-006 closure.
- OQ-10 and OQ-11 follow BD-26 and BD-35.
- X-12 remains open.
- Shared phone extraction and real provider evaluation deferred.
- Status: In Progress pending dependency closure.

### Boundaries

No H-01, H-04, H-05, H-06, X-12 or production
readiness approval is implied.

References:

- closure-reports/DS-T-008_ACCEPTANCE_REVIEW.md
- closure-reports/DS-T-009_ACCEPTANCE_REVIEW.md

## DS-T-008 and DS-T-009 — Final technical closure

Date: 2026-12-30

- DS-T-008: Complete (v1 technical).
- DS-T-009: Complete (v1 technical).
- Backend approval recorded for both components.
- DS-T-006 dependency satisfied through merged PR #169.
- Historical focused regression: 243/243 PASS.
- Shared PII 1.2.0 is the current integration baseline.
- BD-32 remains provisional.
- OQ-10 and OQ-11 follow BD-26 and BD-35.
- Provider selection, TD-SP-03, tokenizer verification,
  shared phone extraction parity and real evaluation remain open.
- See closure-reports/DS-T-008_ACCEPTANCE_REVIEW.md and
  closure-reports/DS-T-009_ACCEPTANCE_REVIEW.md for acceptance boundaries.

### Acceptance boundaries

- Shared PII 1.2.0 remains the current integration baseline.
- Shared PII 1.1.0 verification is historical.
- External provider activation remains unauthorized.
- Real provider evaluation and production wiring remain deferred.
- H-01, H-04, H-05, H-06, X-12 and applicable X-13
  decisions retain their existing status.
- Production Readiness is outside this closure.


## DS-T-010 through DS-T-013 — Technical Acceptance Verification — Historical

- Date: 2026-12-26.
- Source: 5e47b829beeba7e5699212fce4c1c34edf42c75d.
- Original implementation PRs #67, #76, #81–#84, #86, #99 and #102 are merged.
- Link Checker group: 96/96 passed.
- Fact Researcher group: 134/134 passed.
- Verdict Writer group: 96/96 passed.
- Orchestrator group: 123/123 passed.
- Additional privacy and language group: 61/61 passed.
- Combined focused regression: 510/510 passed.
- Full regression: 1110/1110 passed.
- Shared PII v1.1.0: 56/56 passed.
- Dependency consistency passed.
- No failures, errors or skips.
- Existing provider, semantic, privacy and deployment acceptance remains pending.
- All four tasks remain In Progress.
- References: DS-T-010 through DS-T-013 acceptance review reports.


## DS-T-010 through DS-T-013 — Backend decision update (historical)

Date: 2026-12-30

Reviewer: Mohamed — Backend

Current Shared PII integration baseline: 1.2.0.

| Task | Backend decision | Remaining condition |
|---|---|---|
| DS-T-010 | Conditional approval | DS-T-005 and DS-T-008 |
| DS-T-011 | Conditional approval | DS-T-007 and DE payload confirmation |
| DS-T-012 | v1 policies approved | Implementation, tests and CI |
| DS-T-013 | Conditional approval | DS-T-009 through DS-T-012 |

OQ-12, OQ-13 and OQ-19 v1 writer policies are recorded
in closure-reports/DS-T-012_ACCEPTANCE_REVIEW.md.

No task is marked complete by this documentation update.

External providers remain disabled pending applicable
authorization and privacy requirements.


## DS-T-012 and DS-T-013 — Writer policy implementation (historical)

- Date: 2026-12-30.
- PR: #171.
- Implementation revision: 415d030a0f852e2c2d19d380dc1b9de97f5b670e.
- OQ-12 provisional confidence behavior implemented.
- OQ-13 request-bound evidence filtering implemented.
- OQ-19 technical failure separation implemented.
- Fixed summary protection implemented.
- Single-language and bilingual draft regression verified.
- Writer execution status propagation implemented.
- Bilingual benchmark: 9/9 passed.
- Focused regression: 295/295 passed.
- Docker main suite: 1152 passed and 13 skipped.
- Real OCR integration: 10/10 passed.
- No OpenAPI contract changes.

Semantic support, confidence calibration and real
provider evaluation remain separate follow-ups.

DS-T-012 awaits official CI and final acceptance recording.
DS-T-013 awaits DS-T-009 through DS-T-012 closure.

No other task status is changed by this update.

## DS-T-010 through DS-T-013 — Final technical closure

Date: 2026-12-30
PR: #171

| Task | Status | Technical acceptance basis |
|---|---|---|
| DS-T-010 | Complete (v1 technical) | DS-T-005 and DS-T-008 complete |
| DS-T-011 | Complete (v1 technical) | DS-T-007 complete and DE payload compatibility confirmed |
| DS-T-012 | Complete (v1 technical) | Approved writer policies implemented and verified |
| DS-T-013 | Complete (v1 technical) | DS-T-009 through DS-T-012 dependencies satisfied |

The Backend conditions are satisfied within the original
component acceptance scope.

This record supersedes earlier pending component statuses.
Search policy, semantic support, confidence calibration,
real providers, deployment wiring, PD-02/03 and operational
acceptance remain separate follow-ups.

### Verification evidence

Verified implementation head:
`f2f076d07406abdfbe8a81f8cbd2dada11a85b15`

- Backend CI: 52709382943 — SUCCESS.
- Data Engineering CI: 52709382991 — SUCCESS.
- Data Science CI: 52709383048 — SUCCESS.
- Shared PII integration baseline: 1.2.0.
- Shared PII 1.1.0 evidence is historical.
- The recorded 13 ONNX-dependent skips remain a coverage limitation.

### Acceptance boundaries

H-01, H-04, H-05, H-06, X-12, applicable X-13 decisions,
source governance, licensing, privacy, G9 and Production
Readiness retain their existing status.

No real network fetching, external provider activation,
model promotion or production quality approval is granted.
