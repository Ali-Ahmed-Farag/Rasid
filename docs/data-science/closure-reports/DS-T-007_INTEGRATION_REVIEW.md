# DS-T-007 — Retrieval Integration Review

Owner: Amr Nabil — Data Science
Date: 2026-12-26
Service: rasid-ai
Source commit: 5e47b829beeba7e5699212fce4c1c34edf42c75d

Status: Complete (v1 technical).
Real Qdrant integration remains pending under DS-T-019.

## 1. Existing implementation

The retrieval implementation is already merged into main.

Step 471 focused regression results:

- Retrieval tests: 43/43 passed.
- Embedding tests: 32/32 passed.
- BGE-M3 tests: 18/18 passed.
- Fact research RAG tests: 8/8 passed.

These focused groups are not additional full-suite counts.

## 2. Shared embedding configuration

Canonical configuration: config/embeddings.json.

- Model ID: BAAI/bge-m3.
- Revision: 5617a9f61b028005a4858fdac845db406aefb181.
- Model slug: bge-m3.
- Vector dimension: 1024.
- Declared license: MIT.
- Registered manifest files: 13.

The candidate is approved for initial integration only.

The DE and DS configuration loaders returned matching
identity and dimension values.

All 15 DE candidate tests passed.

Actual local model assets were verified offline.

## 3. Real multilingual inference

Environment: Google Cloud Shell / Linux Docker.

- Network disabled.
- Read-only container filesystem.
- Read-only model and configuration mounts.
- CPU limit: 2.
- Memory limit: 3 GiB.
- Tokenizers: 0.22.2.
- ONNX Runtime: 1.32.0.
- Verified initialization: 14.745 seconds.

| Language | Dimension | L2 norm | Latency ms |
|---|---:|---:|---:|
| English | 1024 | 0.99999996 | 191.751 |
| Arabic | 1024 | 1.00000005 | 187.044 |
| Egyptian Arabic | 1024 | 1.00000005 | 239.084 |
| Mixed | 1024 | 0.99999994 | 191.449 |

All four vectors were finite and accepted by the
existing retrieval vector validator.

Repeated inference produced zero observed differences
for the four tested samples.

## 4. Tokenizer compatibility

The pinned tokenizer was tested separately using:

- Special tokens enabled.
- No padding.
- Right truncation.
- Maximum sequence length of 512 tokens.

All four language groups passed the short-input
and truncation checks.

The historical tokenizer-compatibility.log contains
an unsuccessful earlier experiment and is retained
as historical evidence.

The new verification uses the current locked runtime.

## 5. Resource evidence

- Peak container memory: 1,935,396,864 bytes.
- Memory limit: 3,221,225,472 bytes.
- Observed utilization: approximately 60.1%.
- OOM events: zero.
- OOM kills: zero.

These measurements are exploratory and do not establish
production capacity or concurrency guarantees.

## 6. Qdrant integration boundaries

The existing architecture defines claims_current
as the retrieval alias.

rasid-ai remains a read-only retrieval consumer.

No collection creation, point upsert, deletion,
or alias management was introduced.

Outstanding integration requirements:

- DE payload schema and representative fixtures.
- Collection initialization and claims_current alias.
- Confirmed vector and search configuration.
- Internal connectivity and protocol configuration.
- Read-only credentials and permissions.
- Startup dependency verification.
- Provenance and source-display acceptance.
- Real retrieval integration tests.

No Qdrant contract or deployment setting was invented.

## 7. Limitations

The inference inputs are four synthetic samples.

The tokenizer checks do not establish independent
DE encoder output parity.

A real DE encoder is not available in this baseline.

No real Qdrant query was executed in this verification.

Vector validity does not establish retrieval relevance,
ranking quality or semantic evidence support.

The model remains an initial integration candidate.

## 8. Acceptance conditions (historical)

DS-T-007 remains In Progress pending:

- Required dependency acceptance.
- DE retrieval artifacts and encoder availability.
- Cross-encoder compatibility verification.
- Real Qdrant integration.
- Applicable privacy and provenance acceptance.
- Authorized reviewer approval.

No final model promotion or production readiness is claimed.

## 9. Evidence

- ../evidence/closure/ds-t-007-real-embedding-verification.log
- ../evidence/embeddings/bge-m3-real-inference.log
- ../evidence/embeddings/bge-m3-cpu-benchmark.md
- ../components/retrieval/RETRIEVAL.md
- ../components/retrieval/RETRIEVAL_SOURCES.md
- config/embeddings.json
- ai/model-assets/bge-m3-candidate.json


## Backend technical closure decision

Decision date: 2026-12-30

Reviewer: Mohamed — Backend 1 and Backend 2

PR: #168

Backend decision: APPROVED — Technical Closure.

The following decisions supersede earlier pending
Backend integration requirements.

### 1. Qdrant connectivity

| Property | Approved configuration |
|---|---|
| Protocol | REST |
| Internal network | net-kb |
| Port | 6333 |
| Endpoint configuration | RASID_QDRANT_URL |
| Credential configuration | RASID_QDRANT_API_KEY |

Deployment configuration and network wiring belong to G9.

### 2. Access control

The rasid-ai service requires read-only Qdrant access.

Write access is restricted to pipelines and kb-init.

Each client service receives its own credential value
through RASID_QDRANT_API_KEY.

Credentials must be injected through environment secrets.
No credential values are recorded in this document.

Implementation and operational verification remain
assigned to G9.

### 3. Startup dependencies

The required startup sequence is:

1. Qdrant becomes healthy.
2. kb-init completes successfully.
3. models-init completes successfully before rasid-ai starts.
4. rasid-ai starts after all required prerequisites succeed.

No ordering between models-init and kb-init is implied
beyond their respective dependencies.

### 4. Service responsibility boundaries

rasid-ai is a read-only retrieval consumer.

It must not perform:

- Collection creation or modification.
- Point upserts.
- Point deletion.
- Alias creation or management.

Collection lifecycle and ingestion remain outside
the Data Science runtime responsibility.

### 5. Deferred integration work

| Obligation | Destination |
|---|---|
| Actual Qdrant client implementation | DS-T-019 |
| Retrieval prepare() startup wiring | DS-T-019 |
| Real Qdrant integration verification | DS-T-019 |
| Compose and service networking | G9 |
| Credential provisioning | G9 |
| Target environment resource verification | G9 / DS-T-019 |
| Cross-Encoder numerical parity | Separate DS/DE follow-up |

The actual Qdrant client and prepare() startup wiring
have not yet been implemented.

Existing embedding and retrieval component tests
do not establish real Qdrant connectivity.

Real Qdrant integration and numerical parity do not
block Backend v1 technical closure acceptance.

### 6. Data Engineering confirmation (historical)

DE confirmation remains pending for:

- Compatibility with the approved C-DE-14 payload.
- claims_current as the fixed retrieval alias.

No DE approval is inferred from Backend acceptance.

### 7. Acceptance boundaries

Backend approves Complete (v1 technical) once the
remaining DE confirmations and PR conditions are met.

The following remain outside this acceptance:

- Final Model Promotion.
- H-04 approval.
- Cross-Encoder Numerical Parity Acceptance.
- Production Readiness.

### 8. Current disposition (historical)

Backend technical review: APPROVED.

Data Engineering confirmation: PENDING.

Final consolidated closure: PENDING.

DS-T-007 remains In Progress until the remaining
closure conditions are satisfied.

## Published DE contract compatibility verification

Date: 2026-12-30.

Verified synchronized source commit:
fdb184fb2723e2043690b96a1d1570528138f21a.

The published DE-T-060 payload schema is now available on main.
This supersedes the earlier pending schema-delivery requirement.

Verification results:

- Actual published DE schema compatibility: 46/46 passed.
- Retrieval regression: 43/43 passed.
- Embedding regression: 32/32 passed.
- BGE-M3 adapter: 5 passed, 13 ONNX-dependent tests skipped.
- Fact research regression: 33/33 passed.
- Sources regression: 7/7 passed.
- UserReports contract: 4/4 passed.
- Total focused regression: 124 passed, 13 skipped.
- Shared embedding identity and pinned revision: PASS.
- Vector dimension 1024: PASS.
- Dependency consistency: PASS.

All compatibility tests used synthetic payloads.
No real Qdrant connection or external provider was used.

The published schema was consumed without modifying DE artifacts.

### Remaining acceptance (historical)

- DE confirmation of C-DE-14 compatibility.
- DE confirmation of claims_current as the fixed read alias.
- DE confirmation of remaining search/filter requirements.
- Authorized technical closure and final-head review.

Actual Qdrant client, startup wiring and integration remain
assigned to DS-T-019 under the recorded Backend decision.

Collection initialization, read-only permissions, G9 wiring,
independent encoder parity, ONNX coverage, H-04, privacy,
source governance and production readiness remain open.

DS-T-007 remains In Progress.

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
