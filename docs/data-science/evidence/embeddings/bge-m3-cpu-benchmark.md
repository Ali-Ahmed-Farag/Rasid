# BGE-M3 Candidate CPU Benchmark

Date: 2026-12-25.

Model: BAAI/bge-m3.

Revision: 5617a9f61b028005a4858fdac845db406aefb181.

Runtime: ONNX CPU, FP32, batch size 1.

Synthetic multilingual inputs; offline execution.

| CPU | Tokens | Language | P50 ms | P95 ms | Peak RSS MiB |
|---:|---:|---|---:|---:|---:|
| 1 | 32 | english | 352.96 | 431.54 | 1519.25 |
| 1 | 32 | arabic | 354.92 | 358.09 | 1519.25 |
| 1 | 32 | egyptian | 349.33 | 396.31 | 1519.25 |
| 1 | 32 | mixed | 358.05 | 361.47 | 1519.25 |
| 1 | 128 | english | 1210.38 | 1291.27 | 1527.99 |
| 1 | 128 | arabic | 1210.33 | 1286.36 | 1527.99 |
| 1 | 128 | egyptian | 1208.74 | 1270.64 | 1528.12 |
| 1 | 128 | mixed | 1207.12 | 1254.99 | 1528.12 |
| 1 | 256 | english | 2455.10 | 2504.19 | 1539.94 |
| 1 | 256 | arabic | 2457.20 | 2517.69 | 1539.94 |
| 1 | 256 | egyptian | 2455.17 | 2488.30 | 1540.19 |
| 1 | 256 | mixed | 2453.32 | 2508.71 | 1540.19 |
| 1 | 512 | english | 6575.18 | 6643.95 | 1563.91 |
| 1 | 512 | arabic | 6646.39 | 6666.36 | 1563.91 |
| 1 | 512 | egyptian | 6655.87 | 6914.06 | 1564.83 |
| 1 | 512 | mixed | 6615.33 | 6666.54 | 1564.83 |
| 2 | 32 | english | 325.51 | 329.75 | 1519.38 |
| 2 | 32 | arabic | 325.04 | 326.12 | 1519.38 |
| 2 | 32 | egyptian | 329.66 | 335.94 | 1519.38 |
| 2 | 32 | mixed | 323.26 | 325.73 | 1519.38 |
| 2 | 128 | english | 1140.16 | 1152.34 | 1527.99 |
| 2 | 128 | arabic | 1280.12 | 2676.62 | 1527.99 |
| 2 | 128 | egyptian | 1167.63 | 1268.22 | 1527.99 |
| 2 | 128 | mixed | 1173.48 | 1252.41 | 1527.99 |
| 2 | 256 | english | 2444.25 | 2652.96 | 1537.49 |
| 2 | 256 | arabic | 2412.16 | 2578.47 | 1537.49 |
| 2 | 256 | egyptian | 2397.75 | 2491.07 | 1537.74 |
| 2 | 256 | mixed | 2410.70 | 2509.57 | 1537.74 |
| 2 | 512 | english | 6349.97 | 6424.10 | 1561.48 |
| 2 | 512 | arabic | 6270.30 | 6336.44 | 1561.50 |
| 2 | 512 | egyptian | 6251.55 | 6353.35 | 1562.46 |
| 2 | 512 | mixed | 6212.36 | 6242.56 | 1562.46 |

## CPU comparison

| Tokens | 1 CPU mean P50 ms | 2 CPU mean P50 ms | Speedup |
|---:|---:|---:|---:|
| 32 | 353.82 | 325.87 | 1.09x |
| 128 | 1209.14 | 1190.35 | 1.02x |
| 256 | 2455.20 | 2416.22 | 1.02x |
| 512 | 6623.19 | 6271.04 | 1.06x |

## Execution summary

- Measured inferences: 160.
- Warm-up inferences: 32.
- CPU configurations: 1 and 2.
- Languages: English, Arabic, Egyptian Arabic and mixed.
- Token lengths: 32, 128, 256 and 512.
- Five measured runs per configuration.
- Read-only model volume.
- Network disabled.

## Limitations

- Synthetic inputs only.
- Exploratory latency measurements.
- Five runs are insufficient for production tail-latency claims.
- CPU comparison uses the mean of per-language medians.
- Not an end-to-end service benchmark.
- DE implementation parity remains pending.
- Candidate selection is not final.
