# Local OCR Benchmark

Task: DS-T-014
Date: 2026-12-22
Status: Preliminary evaluation completed.

## Configuration

- Tesseract 5.5.0
- Languages: eng+ara
- OEM: 1
- PSM: 3
- Container: 1 CPU, 512 MiB RAM
- Network disabled
- Synthetic images generated in memory

## Results

| Profile | English CER | Arabic CER | Mixed CER | Exact |
|---|---:|---:|---:|---:|
| PNG 48px | 0% | 21.84% | 47.46% | 9/12 |
| PNG 24px | 0% | 21.84% | 35.59% | 9/12 |
| JPEG 48px | 0% | 21.84% | 47.46% | 9/12 |
| WebP 48px | 0% | 21.84% | 47.46% | 9/12 |

- Total executions: 48
- Unique reference texts: 12
- Exact matches: 36/48
- English WER: 0%
- Arabic WER: 23.53%
- Mixed WER: 40%
- Median latency range: 0.752-0.809 seconds
- Maximum observed latency: 0.948 seconds

## Configuration Comparison

Eight language-order and PSM combinations were evaluated
using 96 direct engine executions.

Retain eng+ara with PSM 3 provisionally.

## Known Limitations

- One Arabic sentence consistently produces empty output.
- Mixed-language word ordering and recognition errors.
- Bidirectional marks may affect shared PII detection.
- Small synthetic dataset with repeated reference texts.
- No representative real-world accuracy evaluation.
- No approved production accuracy threshold.
- Metric normalization is not runtime PII normalization.

## Acceptance

Benchmark execution completed successfully.
Production accuracy acceptance remains pending.
Tesseract remains a provisional engine candidate.
