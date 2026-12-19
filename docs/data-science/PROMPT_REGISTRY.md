# Prompt registry

## Current scope

DS-T-023 provides a local prompt inventory at ai/prompts/registry.json.
Each entry records a unique version, relative file path and SHA-256.
The current loader selects draft message-analyzer-v2.
Historical message-analyzer-v1 is retained unchanged in the registry.

The registry format is internal to rasid-ai. It does not define a new
public API or approve any provider, prompt or release.

## Text identity

Decode prompt files as strict UTF-8. Normalize CRLF and CR to LF.
Hash the resulting UTF-8 text. Spaces and the final newline are significant.
Reject a leading BOM and empty content.

This matches Python read_text newline handling and avoids platform-only
hash changes. It identifies canonical prompt text rather than raw disk
bytes or a provider-specific request wrapper.

## Verification

verify_prompt_registry checks version and file uniqueness, content hashes
and complete coverage of .txt files beneath the supplied prompt root.
It rejects missing files, unknown inventory files and invalid metadata.

load_message_prompt verifies the registry before returning the registered
message-analyzer-v2 text. Invalid loading returns internal_error.

The formatting adapter and analyzer still accept injected prompt strings
for isolated tests and dependency injection. The actual production
pipeline must construct them using verified loading.
Provider role wrappers and token accounting retain their own requirements.

## Updating a prompt

Create a new versioned prompt file and a unique registry entry.
Review the text and its expected canonical hash together.
Update the consuming version and its file selection together.
Keep previous versions when reproducibility requires them.

The registry is a reproducibility check. Anyone able to change both
the prompt and expected hash can change this record.
Git review and release controls remain necessary.

## Verification commands

```bash
docker build --file ai/Dockerfile.test --tag rasid-ai-test:ds-t-023-registry ai
docker run --rm --network none rasid-ai-test:ds-t-023-registry python -m pip check
docker run --rm --network none rasid-ai-test:ds-t-023-registry
```

## Remaining acceptance

The release manifest must link the actual prompt, LLM, baseline, embedding,
dataset and test-set identities under the established release identifier.
Evaluation reports must carry their required component versions.

These component identities are not available from the prompt inventory.
No placeholder release or invented provider identity is emitted.
DS-T-023 remains In progress until its original acceptance criteria
and release/report integration are evidenced.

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
