# Retrieval-to-source linkage

## Implemented behavior

retrieve_claim_evidence scrubs the claim before asynchronous local embedding
and retrieval through the existing prepared Retriever.

Returned payloads are copied into request-local JSON text snapshots.
Selections refer to the particular retrieval result object.
Unknown, negative and boolean indices and cross-batch selections are rejected.

build_retrieval_sources requires a trusted source_is_approved callback
for every selected source. Only exact True permits projection.
The callback receives a detached copy and cannot mutate the stored payload
through its argument.

Only type/title/url reach the existing source builder and assembler.
The existing five source URL policies, generic UserReports title,
ordered deduplication and eight-source limit remain in effect.
Analysis-supplied sources cannot replace the selected list.

An empty selection produces no sources without needing approval.
Rejection fails the selected source-building operation, matching the existing
builder. This does not select a new DE retrieval-batch filtering policy.

## Trust and integration limits

Real approval must enforce provenance, license and display permission using
governed artifacts. Test callbacks and fictional licenses prove no real rights.

The batch binds selections to one retrieval operation. It does not authenticate
Qdrant, approve a schema or protect against arbitrary code executing in the
trusted service process.

Batch and selection objects are internal and must never be returned as public
responses. Their repr hides content. No global registry or public evidenceId
is introduced. Request-owning code must release them when done.

The embedding implementation must be local. Actual offline model identity,
DE schema approval and real adapter integration remain separate prerequisites.
The helper selects no fallback provider or verdict.

## Deadlines and errors

One per-call monotonic deadline includes scrubbing, embedding, retrieval and
snapshot construction. Elapsed time is checked after synchronous work.
Async timeouts cannot preempt arbitrary synchronous implementations.
The scan-wide deadline remains the orchestrator's responsibility.

Cancellation and existing RetrievalValidationError are preserved.
The wrapper timeout maps to ai_timeout.

## Verification and remaining acceptance

Run:

```bash
bash ai/scripts/run_ci_tests.sh
```

The locked Linux run passed 372 tests without failures or skips.
Fifteen new methods cover source linkage and privacy/deadline boundaries.
The existing three failure-detection checks and pip check passed.

DE must supply actual contracts and governed-source metadata.
DS must connect the real local model, Qdrant adapter and approved source policy.

Reasons must stay supported by sources retained after deduplication and trimming.
The owning writer/orchestrator/evaluation work must establish that semantic
linkage. This mapper alone does not prove it.

DS-T-006 and DS-T-007 remain In progress until their original acceptance
criteria and integration obligations have evidence.
DS-T-011 is not implemented by these helpers.
