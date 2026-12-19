# Retrieval Components

Task: DS-T-007. Status: In progress.

## Implemented scope

- Validate actual model and active-alias dimensions against vectorSize.
- Validate dense query vector shape and finite numeric values.
- Load an explicitly supplied local DE JSON Schema.
- Require the nine established payload fields.
- Validate payloads against that supplied schema and return detached copies.
- Expose an internal read-only adapter boundary, not a REST/gRPC contract.
- Read only through the fixed claims_current alias.
- Disable retrieval until preparation verifies model and alias dimensions.
- Revoke readiness when preparation is retried and fails.
- Require explicit result limit, score threshold and timeouts.
- Preserve cancellation and sanitize adapter/validation failures.
- Reject incomplete payloads and responses exceeding the requested limit.
- No collection creation, upsert, deletion or alias movement is implemented.
- No content, vectors or payloads are logged by these modules.

## Verification evidence

Twenty-seven focused retrieval tests passed on Windows/Python 3.11.8.
The full Windows suite discovered 214 tests: 213 passed and one POSIX-only
live-server test was skipped. pip check passed.

Independent review archive verification on Linux/Python 3.12.16 passed
all 214 tests without skips using requirements-test.lock.txt.
pip check passed.

Retrieval tests use fictional schemas, dimensions, vectors and adapter
substitutes. These results do not establish real Qdrant/model integration.

## Required integration and decisions

- DE shared embeddings.json with actual modelId/modelSlug/version/vectorSize.
- Pinned model assets and actual model dimension/embedding integration.
- Approved DE payload-schema.json and representative payload fixtures.
- DE-owned claims_current alias and collection initialization.
- Approved REST/gRPC protocol, search settings, filters and dedup policy.
- Real adapter implementation and Qdrant integration evidence.
- Startup/lifespan wiring and alias/model dimension checks against real assets.
- OQ-13/15/18 and AGR-1/8 remain recorded dependencies.
- Proposed C-2 evidenceId ownership/format remains pending approval.
  No public evidenceId field is introduced.
- Optional query/passage prefixes require shared-contract agreement.
- B1 decisions remain provisional pending X-12.

## Schema-loader limitations

The loader requires a declared supported JSON Schema dialect and does not
download external references. Format annotations are not enforced; timestamp
format/TZ remains pending DE approval. Compatibility with the actual DE
schema is unverified. A schema loading successfully does not establish its
approval, provenance, license correctness or PII safety.

## 2026-12-19 retrieval/source integration helper

See RETRIEVAL_SOURCES.md and the dated progress record for request-local
selection and source projection.
The locked Linux run passed 372 tests without failures, errors or skips.
Actual governance approval, DE contracts, model/adapter integration and
semantic support of explanations remain outstanding.
The task remains In progress.
