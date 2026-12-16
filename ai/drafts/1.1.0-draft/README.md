# Bilingual measurement draft

Status: B1_CHG_PROPOSED_PENDING_MEASUREMENT.

This draft is not active. The current contract remains ai/openapi.yaml.
Examples are wholly fictional and confidence values are placeholders.
No model, latency, token or evaluation measurements have been run.

Require Arabic and English summaries and paired reasons.
Do not send a language header, flag or request marker to AI.
All other fields retain the current contract shape.

Retain source-language ThreatFeed, FactCheck and KnowledgeBase titles.
KnowledgeBase uses DE-provided payload.title without DS generation or title_en.
Backend translates fixed UserReports and ModelAnalysis titles by type.

Compare single-language and bilingual p50/p95 across all three routes
on the same VPS, alongside embedding measurements and tokens per scan.
The 6000-token budget and 20s/70s internal budgets remain provisional.
Local results remain provisional pending X-01 and X-03.
Activation requires measurement and a team decision.
