# Bilingual Runtime Benchmark

- Owner: Amr Nabil
- Date: 2026-12-24
- Checkpoint: BIL-06
- Status: Offline tooling verified
- Production acceptance: Pending
- Active contract: 1.0.0
- Draft contract: 1.1.0-draft

## Results

| Route | Mode | Valid | p50 ms | p95 ms | Input | Output | Total |
|---|---|---:|---:|---:|---:|---:|---:|
| text | single | 20/20 | 2.961 | 3.097 | 2674 | 186 | 2860 |
| text | bilingual | 20/20 | 4.391 | 5.938 | 3060 | 243 | 3303 |
| link | single | 20/20 | 2.878 | 3.606 | 1658 | 143 | 1801 |
| link | bilingual | 20/20 | 4.207 | 4.990 | 2044 | 200 | 2244 |
| image | single | 20/20 | 3.691 | 3.972 | 2624 | 186 | 2810 |
| image | bilingual | 20/20 | 5.127 | 5.867 | 3010 | 243 | 3253 |

## Methodology

- Google Cloud Shell with locked Docker dependencies.
- Network disabled during execution.
- Three routes and two contract modes.
- 20 measured scans per group.
- 3 excluded warm-up scans per group.
- 120 measured scans and 18 warm-up scans.
- Synthetic budget: 20000 units.
- Timeout: 5 seconds.
- Retries disabled.
- Alternating mode execution order.
- p50: Median.
- p95: Nearest-rank percentile.
- Usage unit: UTF-8 bytes, not real model tokens.

## Evidence

See `../evidence/benchmarks/bilingual-offline-benchmark.json`.

The report contains aggregate measurements without raw
request content, prompts or model replies.

## Limitations

- Scripted local provider responses only.
- Simulated OCR, retrieval and link checking.
- No real tokenizer or embedding measurements.
- Fixed Unsure responses without cited reasons.
- Semantic and translation quality remain unevaluated.
- Identity scrubber restricted to synthetic inputs.
- Production H-01 compliance remains unverified.
- Generic service failure classification is coarse.
- Local latency does not establish target VPS performance.
- Synthetic budget does not define production policy.

## Remaining Requirements

- Approved provider and privacy decisions.
- Production PII integration.
- Real provider token and latency measurements.
- Representative Arabic and English evaluation.
- Evidence-backed bilingual reason evaluation.
- Target VPS and embedding measurements.
- Backend coordination and team activation approval.

BIL-06 verifies offline measurement tooling only.
BIL-07 remains pending.
