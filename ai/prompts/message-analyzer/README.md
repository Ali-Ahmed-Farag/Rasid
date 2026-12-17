# Message Analyzer Prompt

Version: message-analyzer-v1.
Status: draft for offline testing; not measured or approved for production.

This prompt requests the internal claims/links/entities output only.
Phones are extracted locally using the shared DE rules before scrubbing.
The agent must pass only scrubbed input to this prompt.

JSON separation is an implementation safeguard, not a demonstrated
prompt-injection defense. Actual provider role separation, extraction quality,
PII behavior and Arabic/Egyptian performance require evaluation.

Preserve PD-05 and all pending decision statuses.
