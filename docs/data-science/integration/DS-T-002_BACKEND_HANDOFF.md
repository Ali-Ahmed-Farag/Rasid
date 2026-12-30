# DS-T-002 - Backend Runtime Integration Handoff

## 1. Status

Backend review permits merging PR #144 with passing CI and
the Create a merge commit strategy.

DS-T-002 remains In progress pending DE approval, the approved
shared embedding configuration and Backend G9 Compose integration.

## 2. Dockerfile Responsibilities

| Dockerfile | Responsibility |
|---|---|
| ai/Dockerfile.model-service | Selected candidate local-model HTTP runtime |
| ai/Dockerfile.models-init | One-time model and OCR asset initialization |
| ai/Dockerfile.models-runtime | External OCR asset validation environment |
| ai/Dockerfile | Existing offline integration runtime |
| ai/Dockerfile.test | Automated tests and CI |
| ai/Dockerfile.ocr-test | Dedicated OCR integration testing, if present |

Existing Dockerfiles are retained to avoid disrupting established
test and integration workflows.

## 3. Model Configuration

- Model: BAAI/bge-m3.
- Model slug: bge-m3.
- Revision: 5617a9f61b028005a4858fdac845db406aefb181.
- Dense vector dimension: 1024.
- Local CPU ONNX inference.
- Maximum embedding sequence length: 512 tokens.
- OCR languages: Arabic and English.
- Model and OCR assets are pinned and verified.
- DE approval and preprocessing parity remain pending.
- The candidate configuration is not a substitute for the
  approved shared config/embeddings.json.

## 4. Build Images

Run from the repository root:

    docker build -f ai/Dockerfile.models-init -t rasid-models-init:candidate ai
    docker build -f ai/Dockerfile.model-service -t rasid-ai:model-service-candidate ai

## 5. Shared Volumes

    docker volume create rasid-models
    docker volume create rasid-model-cache

The initializer mounts both volumes writable.
The service mounts rasid-models at /models read-only.
Volume ownership must permit initializer UID/GID 10001.

The cache volume is used by the initializer only.

## 6. Initialization

Requires the approved shared config/embeddings.json and network
access to the pinned public model repository.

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
      rasid-models-init:candidate \
      --config /config/embeddings.json \
      --manifest /manifests/bge-m3-candidate.json \
      --root /models --download --include-ocr

The service must start only after successful initialization.
Existing model assets are verified before reuse.

## 7. Offline Asset Verification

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
      rasid-models-init:candidate \
      --config /config/embeddings.json \
      --manifest /manifests/bge-m3-candidate.json \
      --root /models --verify-only --include-ocr

## 8. Runtime Environment

### Required variables

| Variable | Value |
|---|---|
| RASID_AI_RUNTIME_MODE | local-model-integration or local-model-bilingual-draft |
| RASID_AI_SERVICE_KEY | Injected authentication secret |
| RASID_MODEL_CONFIG_PATH | /config/embeddings.json |
| RASID_MODEL_MANIFEST_PATH | /manifests/bge-m3-candidate.json |

### Offline execution and resource settings

| Variable | Value |
|---|---|
| HF_HOME | /models |
| HF_HUB_OFFLINE | 1 |
| TRANSFORMERS_OFFLINE | 1 |
| TESSDATA_PREFIX | /models/ocr/tessdata |
| OMP_THREAD_LIMIT | 1 |
| OMP_NUM_THREADS | 1 |
| OPENBLAS_NUM_THREADS | 1 |
| TOKENIZERS_PARALLELISM | false |

Optional application settings:

- RASID_PII_PATTERNS_PATH
- RASID_LLM_TOKEN_BUDGET (default 6000)
- RASID_LLM_MAX_RETRIES (default 1)

External provider credentials are not required for local integration.
Providing credentials does not activate production providers.

## 9. Runtime Modes

- local-model-integration: established single-language API contract.
- local-model-bilingual-draft: bilingual draft integration contract.

Both modes initialize the verified local model assets.

Bilingual contract promotion remains subject to measurements and
team approval. Production retrieval and external LLM execution
are not activated by these modes.

## 10. Backend Compose Integration

Backend owns the G9 Compose implementation.

Initial integration settings:

- One worker.
- Internal network only.
- No published host port.
- Model volume mounted at /models:ro.
- Config and manifest mounted read-only.
- Read-only root filesystem.
- Writable /tmp using tmpfs.
- Initial memory limit: 3 GiB.
- Benchmark CPU allocation: 2 CPU.
- Healthcheck start period: 60 seconds.
- Start only after successful model initialization.

The existing runtime image CMD starts the HTTP service.

## 11. Healthcheck

Endpoint: GET /v1/health
Internal port: 8000
Authentication: not required.

    python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/v1/health', timeout=5).close()"

Proposed timing:

- interval: 15s
- timeout: 5s
- retries: 3
- start_period: 60s

Expected local integration response:

    {
      "status": "degraded",
      "version": "0.1.0-local-model-bilingual-draft",
      "activeModel": "bge-m3"
    }

HTTP 200 indicates responsiveness.
Degraded is expected with production dependencies disabled.
This healthcheck is not production readiness certification.

## 12. Combined Inference and OCR Benchmark

Executed on 2026-12-25 using the local model runtime image.

Environment:

- 3 GiB container memory limit.
- 2 CPU.
- No additional swap allowance.
- Network disabled.
- Read-only model assets.
- Read-only root filesystem.
- English, Arabic, Egyptian Arabic and mixed-language samples.
- Twelve short-input and twelve long-input workload pairs.
- One embedding operation and one OCR operation scheduled
  concurrently per pair.
- All embedding outputs checked for dimension, finite values
  and unit normalization.

| Metric | Result |
|---|---:|
| completed_pairs | 24 |
| short_pairs | 12 |
| long_pairs | 12 |
| startup_seconds | 12.732 |
| memory_limit_mib | 3072.0 |
| peak_memory_mib | 1766.59 |
| headroom_mib | 1305.41 |
| peak_memory_percent | 57.51 |
| max_embedding_ms | 6826.12 |
| max_ocr_ms | 2180.79 |
| max_combined_ms | 6826.27 |
| ocr_exact_matches | 18 |

Memory events:

- low: 0
- high: 0
- max: 0
- oom: 0
- oom_kill: 0
- oom_group_kill: 0

### Resource Assessment

The selected combined workload completed all 24 pairs under
the proposed 3 GiB limit without OOM events.

The observed peak was approximately 1.725 GiB.

The measured startup duration supports the proposed 60-second
start period as an initial integration setting.

Neither value constitutes a production capacity guarantee.

## 13. OCR Quality Findings

The initial benchmark stopped after an Arabic sample produced
empty OCR output.

Standalone diagnosis reproduced the empty result for the same
Arabic phrase without concurrent embedding inference.

A separate Egyptian Arabic phrase was recognized correctly.
The longer Egyptian Arabic fixture produced a nonempty but
incorrect transcription.

The selected resource benchmark completed 24 pairs with
18 exact OCR matches and six Egyptian Arabic mismatches.

The original failure and standalone diagnosis are retained.

These findings must remain visible in subsequent OCR quality
evaluation. They are not resolved by passing the resource test.

## 14. Benchmark Limitations

- Synthetic fixtures rather than a representative evaluation dataset.
- Repeated inputs rather than independent quality samples.
- Long embedding inputs are subject to model token truncation.
- OCR images are 1200 by 300 pixels, not maximum-size images.
- One concurrent embedding/OCR pair at a time.
- Component-level workload inside the initialized application.
- Not a full concurrent HTTP request benchmark.
- No production retrieval or external LLM workload.
- Final resource settings require G9 deployment verification.

## 15. Backend Review Decision

- Backend permits merge with passing CI.
- Create a merge commit is required.
- Squash and rebase must not be used.
- Three exact Gitleaks checksum fingerprint exceptions approved.
- Compose integration is owned by Backend in G9.
- Residual security risks accepted for development and
  integration only.
- Production security risks must be reviewed again in G9.

## 16. Remaining Closure Requirements

- DE approval of model, revision, license and preprocessing.
- Approved shared config/embeddings.json.
- Backend Compose integration and verification.
- G9 production security and resource review.

DS-T-002 remains In progress.

## 17. Evidence

- ../evidence/runtime/ds-combined-runtime-benchmark.log
- ../evidence/runtime/ds-combined-runtime-initial-failure.log
- ../evidence/ocr/ds-ocr-fixture-diagnosis.log
- ai/scripts/benchmark_combined_runtime.py
