# Prompt registry

## Current scope

DS-T-023 provides a local prompt inventory at ai/prompts/registry.json.
Each entry records a unique version, relative file path and SHA-256.
The initial artifact is message-analyzer-v1, which remains a draft.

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
message-analyzer-v1 text. Invalid loading returns internal_error.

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
