# G9 - Data Science Deployment Handoff

## 1. Document Control

- Owner: Amr Nabil
- Track: Data Science
- Service: rasid-ai
- Date: 2026-12-28
- Tested revision: 0abf94dfb9f546f8c847e161dab293222c174382
- Environment: Google Cloud Shell, Linux x86_64
- Status: Local integration verified

## 2. Docker Images

- Runtime: ai/Dockerfile.model-service
- Initializer: ai/Dockerfile.models-init
- Build context: ai/
- Runtime user: 10001:10001
- Internal port: 8000
- Uvicorn workers: 1

Build commands:

    docker build -f ai/Dockerfile.model-service -t rasid-ai:g9 ai/
    docker build -f ai/Dockerfile.models-init -t rasid-models-init:g9 ai/

## 3. Model Configuration

- Model: BAAI/bge-m3
- Revision: 5617a9f61b028005a4858fdac845db406aefb181
- Vector size: 1024
- Maximum tokens: 512
- Engine: ONNX Runtime CPU
- OCR: Tesseract, Arabic and English
- Configuration: config/embeddings.json
- Manifest: ai/model-assets/bge-m3-candidate.json

## 4. Model Initialization

Create persistent volumes:

    docker volume create rasid-models
    docker volume create rasid-model-cache

Verify volume ownership and writability for UID 10001.

Run the initializer from the repository root:

    docker run --rm --init \
      --read-only \
      --tmpfs /tmp:rw,noexec,nosuid,size=128m \
      --cap-drop ALL \
      --security-opt no-new-privileges \
      --memory 4g --cpus 2 \
      -v rasid-models:/models \
      -v rasid-model-cache:/cache \
      -v "$PWD/config:/config:ro" \
      -v "$PWD/ai/model-assets:/manifests:ro" \
      rasid-models-init:g9 \
      --config /config/embeddings.json \
      --manifest /manifests/bge-m3-candidate.json \
      --root /models --download --include-ocr

The initializer requires controlled outbound access.

The 4 GiB limit follows the existing DS-T-002 handoff.
The actual G9 acquisition passed with 2 GiB RAM and
a 512 MiB temporary filesystem.

Offline verification:

    docker run --rm --init \
      --network none --read-only \
      --tmpfs /tmp:rw,noexec,nosuid,size=128m \
      --cap-drop ALL \
      --security-opt no-new-privileges \
      --memory 1g --cpus 1 \
      -e HF_HUB_OFFLINE=1 \
      -e TRANSFORMERS_OFFLINE=1 \
      -v rasid-models:/models:ro \
      -v "$PWD/config:/config:ro" \
      -v "$PWD/ai/model-assets:/manifests:ro" \
      rasid-models-init:g9 \
      --config /config/embeddings.json \
      --manifest /manifests/bge-m3-candidate.json \
      --root /models --verify-only --include-ocr

Observed results:

- Download: 60 seconds
- Offline verification: 9 seconds
- Verified model files: 13
- Verified OCR files: 2
- Asset size: 2.138 GiB
- Combined volume usage: 4.585 GB

Runtime startup must depend on successful initialization
and verification. Runtime model assets must be read-only.

## 5. Runtime Environment

| Variable | Value |
|---|---|
| RASID_AI_RUNTIME_MODE | local-model-bilingual-draft |
| RASID_AI_SERVICE_KEY | Securely injected secret |
| RASID_MODEL_CONFIG_PATH | /config/embeddings.json |
| RASID_MODEL_MANIFEST_PATH | /manifests/bge-m3-candidate.json |
| RASID_PII_PATTERNS_PATH | /contracts/pii/patterns.json |
| PYTHONPATH | /app:/opt/rasid-shared |
| HF_HOME | /models |
| HF_HUB_OFFLINE | 1 |
| TRANSFORMERS_OFFLINE | 1 |
| TESSDATA_PREFIX | /models/ocr/tessdata |
| OMP_THREAD_LIMIT | 1 |
| OMP_NUM_THREADS | 1 |
| OPENBLAS_NUM_THREADS | 1 |
| TOKENIZERS_PARALLELISM | false |

The established single-language mode is local-model-integration.
Backend must explicitly select the contract-compatible mode.
The tested bilingual draft is not promoted by this handoff.

## 6. Shared PII Integration

The original runtime startup failed because the shared
Python pii package was outside the ai/ build context.

Verified read-only runtime mounts:

| Source | Destination |
|---|---|
| rasid-models volume | /models |
| config/embeddings.json | /config/embeddings.json |
| ai/model-assets/bge-m3-candidate.json | /manifests/bge-m3-candidate.json |
| data-engineering/pii/ | /opt/rasid-shared/pii/ |
| data-engineering/contracts/pii/patterns.json | /contracts/pii/patterns.json |

Required import path:

    PYTHONPATH=/app:/opt/rasid-shared

Verification:

- Shared PII version: 1.2.0
- Shared regression: 68/68 passed
- Trusted scrubber: PASS
- Missing package rejection: PASS
- Missing patterns rejection: PASS
- Invalid version rejection: PASS
- Runtime startup: PASS

Final deployment packaging remains pending coordination.
Do not bypass Shared PII initialization failures.

## 7. Healthcheck

    healthcheck:
      test:
        - CMD
        - python
        - -B
        - -c
        - "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/v1/health', timeout=3).close()"
      interval: 15s
      timeout: 5s
      retries: 3
      start_period: 60s

Observed response:

- HTTP status: 200
- Service status: degraded
- Active model: bge-m3

HTTP 200 confirms responsiveness, not production readiness.

## 8. Recommended Integration Resources

| Resource | Recommendation |
|---|---|
| RAM | 3 GiB |
| CPU | 2 vCPU |
| Additional swap | Disabled |
| Workers | 1 |
| Temporary filesystem | 128 MiB |
| Root filesystem | Read-only |
| Model assets | Read-only |
| User | 10001:10001 |

Use the approved internal Compose network.
Do not expose rasid-ai directly to the public internet.
The local benchmark used network isolation.

## 9. HTTP Runtime Measurements

| Metric | Result |
|---|---:|
| Startup | 21.718 seconds |
| Idle samples | 30 |
| Idle minimum | 1722.15 MiB |
| Idle mean | 1722.28 MiB |
| Idle maximum | 1722.51 MiB |
| Lifetime peak | 1726.64 MiB |
| Idle utilization | 56.07% |
| Idle headroom | 1349.49 MiB |
| Mean idle CPU, one-core basis | 0.34% |
| OOM events | 0 |

Immediate post-restart Docker Stats: 2.141 GiB / 3 GiB.

Docker Stats and cgroup measurements use different accounting.
The restart reading is not a stabilized idle measurement.

## 10. Concurrent Inference and OCR Benchmark

Script: ai/scripts/benchmark_combined_runtime.py

SHA256:
dbecf6e8a67b36b02b391d0735ffab3c50da9f3639810d74e5b3e66271d82c09

Method:

- Real BGE-M3 inference and Tesseract OCR.
- 24 workload pairs, each scheduling embedding and OCR concurrently.
- 12 short and 12 long embedding workloads.
- English, Arabic, Egyptian Arabic and mixed synthetic inputs.
- OCR images: 1200 x 300 pixels.
- Separate isolated benchmark container.
- Memory limit: 3072 MiB.
- CPU limit: 2 vCPU.
- Vector dimensions, finite values and normalization verified.

| Metric | Result |
|---|---:|
| Completed pairs | 24/24 |
| Component operations | 48 |
| Startup | 13.995 seconds |
| Startup peak | 1525.88 MiB |
| Short workload lifetime peak | 1590.15 MiB |
| Overall lifetime peak | 1806.90 MiB |
| Memory headroom | 1265.10 MiB |
| Memory utilization | 58.82% |
| Maximum inference latency | 7388.01 ms |
| Maximum OCR latency | 2552.60 ms |
| Maximum combined latency | 7388.18 ms |
| Total duration | 121 seconds |
| OOM events | 0 |
| Exit code | 0 |

### Workload Latency

| Metric | Short | Long |
|---|---:|---:|
| Mean inference | 244.97 ms | 7138.44 ms |
| Mean OCR | 1528.01 ms | 2301.05 ms |
| Mean combined | 1529.29 ms | 7138.62 ms |

### OCR Exact Matches

| Language | Result |
|---|---:|
| English | 6/6 |
| Arabic | 6/6 |
| Egyptian Arabic | 0/6 |
| Mixed | 6/6 |
| Total | 18/24 |

All component operations completed.
The repeated Egyptian sample failed exact matching.
These results are not representative OCR accuracy metrics.

## 11. Limitations

- Lifetime memory peak includes model initialization.
- HTTP and component measurements used separate containers.
- Concurrent scheduling does not quantify execution overlap.
- Long inputs remain subject to the embedding token limit.
- No maximum-size OCR or multi-request stress test.
- Not a full HTTP analysis or external LLM benchmark.
- Repeated synthetic inputs, not a model-quality evaluation.
- TestClient dependency deprecation warning observed.
- Target VPS and full Compose stack remain unverified.
- No external inference provider was activated.
- Final Shared PII packaging remains pending.

## 12. Responsibilities

Data Science maintains the AI runtime, initializer,
model verification and resource evidence.

Data Engineering maintains shared embedding configuration,
PII reference implementation and shared contract artifacts.

Backend and deployment owners coordinate Compose,
networking, secrets, storage, startup dependencies,
healthchecks and target-host validation.

## 13. Final Disposition

- Runtime candidate: locally verified.
- Model initialization: PASS.
- Offline verification: PASS.
- Shared PII integration: PASS.
- HTTP startup and healthcheck: PASS.
- Concurrent component benchmark: PASS.
- Initial 3 GiB RAM and 2 vCPU allocation: supported
  for the measured workload.
- Final deployment validation: pending.
- Production readiness: not established.
- H-01 and other outstanding gates: unchanged.
- DS task statuses: unchanged.
