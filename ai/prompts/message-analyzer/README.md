# Message Analyzer Prompts

The loader currently selects message-analyzer-v2.
Both versions remain drafts for offline testing.
No production approval or measured extraction quality is claimed.

v2 keeps the existing claims/links/entities JSON shape and requires
an empty model links list. HTTP(S) links are collected locally by
the analyzer and removed from provider-visible text.

v1.txt is retained unchanged for earlier checkpoint reproducibility.
Both canonical text hashes are recorded in the prompt registry.
The current loader rejects loading the historical file as the current prompt.

Phone extraction and PII rules retain their shared DE dependency.
JSON key separation is not a demonstrated prompt-injection defense.
Provider role separation, privacy, Arabic/Egyptian quality and prompt
evaluation remain outstanding.

Preserve PD-05 and existing decision statuses.
