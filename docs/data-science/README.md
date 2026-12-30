# Rasid — Data Science Documentation

Documentation for the `rasid-ai` service.

## Implementation Status

See [Implementation Progress](IMPLEMENTATION_PROGRESS.md)
for task status, dependencies, decisions, and acceptance evidence.

Technical closure does not imply formal security acceptance,
model-quality acceptance, or production readiness.

## Documentation Index

### architecture

Pipeline architecture and response assembly.

- [ORCHESTRATOR](architecture/ORCHESTRATOR.md)
- [RESPONSE_ASSEMBLY](architecture/RESPONSE_ASSEMBLY.md)

### benchmarks

Performance and quality evaluation reports.

- [BILINGUAL_BENCHMARK](benchmarks/BILINGUAL_BENCHMARK.md)
- [DS-T-014_OCR_EVALUATION_REPORT](benchmarks/DS-T-014_OCR_EVALUATION_REPORT.md)
- [OCR_BENCHMARK](benchmarks/OCR_BENCHMARK.md)

### closure-reports

Technical closure and acceptance records.

- [DS-T-002_FINAL_CLOSURE_REPORT](closure-reports/DS-T-002_FINAL_CLOSURE_REPORT.md)
- [DS-T-003_FINAL_CLOSURE_REPORT](closure-reports/DS-T-003_FINAL_CLOSURE_REPORT.md)
- [DS-T-004_CLOSURE_REVIEW](closure-reports/DS-T-004_CLOSURE_REVIEW.md)
- [DS-T-005_ACCEPTANCE_REVIEW](closure-reports/DS-T-005_ACCEPTANCE_REVIEW.md)
- [DS-T-006_ACCEPTANCE_REVIEW](closure-reports/DS-T-006_ACCEPTANCE_REVIEW.md)
- [DS-T-007_INTEGRATION_REVIEW](closure-reports/DS-T-007_INTEGRATION_REVIEW.md)
- [DS-T-008_ACCEPTANCE_REVIEW](closure-reports/DS-T-008_ACCEPTANCE_REVIEW.md)
- [DS-T-009_ACCEPTANCE_REVIEW](closure-reports/DS-T-009_ACCEPTANCE_REVIEW.md)
- [DS-T-010_ACCEPTANCE_REVIEW](closure-reports/DS-T-010_ACCEPTANCE_REVIEW.md)
- [DS-T-011_ACCEPTANCE_REVIEW](closure-reports/DS-T-011_ACCEPTANCE_REVIEW.md)
- [DS-T-012_ACCEPTANCE_REVIEW](closure-reports/DS-T-012_ACCEPTANCE_REVIEW.md)
- [DS-T-013_ACCEPTANCE_REVIEW](closure-reports/DS-T-013_ACCEPTANCE_REVIEW.md)
- [DS-T-014_CLOSURE_REVIEW](closure-reports/DS-T-014_CLOSURE_REVIEW.md)

### components/agents

Analysis agents and error handling.

- [AGENT_ERROR_HANDLING](components/agents/AGENT_ERROR_HANDLING.md)
- [FACT_RESEARCHER](components/agents/FACT_RESEARCHER.md)
- [LINK_CHECKER](components/agents/LINK_CHECKER.md)
- [MESSAGE_ANALYZER](components/agents/MESSAGE_ANALYZER.md)
- [VERDICT_WRITER](components/agents/VERDICT_WRITER.md)

### components/fetcher

Safe URL fetching and rejection rules.

- [FETCH_REJECTIONS](components/fetcher/FETCH_REJECTIONS.md)
- [SAFE_URL_FETCHER](components/fetcher/SAFE_URL_FETCHER.md)

### components/llm

LLM integration and prompt management.

- [LLM_ADAPTER](components/llm/LLM_ADAPTER.md)
- [PROMPT_REGISTRY](components/llm/PROMPT_REGISTRY.md)

### components/ocr

Local OCR implementation.

- [LOCAL_OCR](components/ocr/LOCAL_OCR.md)

### components/retrieval

Embeddings and evidence retrieval.

- [EMBEDDINGS_CONFIG](components/retrieval/EMBEDDINGS_CONFIG.md)
- [RETRIEVAL](components/retrieval/RETRIEVAL.md)
- [RETRIEVAL_SOURCES](components/retrieval/RETRIEVAL_SOURCES.md)

### contracts

API contracts and compatibility reviews.

- [DS-T-001_CONTRACT_REVIEW](contracts/DS-T-001_CONTRACT_REVIEW.md)
- [DS-T-017_CONTRACT_COMPATIBILITY](contracts/DS-T-017_CONTRACT_COMPATIBILITY.md)

### deployment

Runtime and deployment handoffs.

- [G9_DS_DEPLOYMENT_HANDOFF](deployment/G9_DS_DEPLOYMENT_HANDOFF.md)

### integration

Backend and service integration guides.

- [BACKEND_INTEGRATION_GUIDE](integration/BACKEND_INTEGRATION_GUIDE.md)
- [DE-T-032_DS_REVIEW_PROTOCOL](integration/DE-T-032_DS_REVIEW_PROTOCOL.md)
- [DS-T-002_BACKEND_HANDOFF](integration/DS-T-002_BACKEND_HANDOFF.md)

### security

Privacy, security, logging, and licensing.

- [BD-95_DS_INTEGRATION_REPORT](security/BD-95_DS_INTEGRATION_REPORT.md)
- [H01_KNOWN_PII_GAPS](security/H01_KNOWN_PII_GAPS.md)
- [LOGGING_POLICY](security/LOGGING_POLICY.md)
- [OCR_LICENSE_REVIEW](security/OCR_LICENSE_REVIEW.md)
- [OCR_PII_FINDINGS](security/OCR_PII_FINDINGS.md)
- [PRIVACY_DISPOSITION_REGISTER](security/PRIVACY_DISPOSITION_REGISTER.md)

### testing

Automated testing and CI documentation.

- [CI_TESTS](testing/CI_TESTS.md)

## Evidence Archive

Historical evidence is preserved without modifying its contents.
Paths recorded inside historical logs may refer to the
repository structure at the time of execution.

| Category | Files |
| --- | ---: |
| [benchmarks](evidence/benchmarks/) | 1 |
| [ci](evidence/ci/) | 6 |
| [closure](evidence/closure/) | 8 |
| [deployment](evidence/deployment/) | 1 |
| [embeddings](evidence/embeddings/) | 10 |
| [models](evidence/models/) | 14 |
| [ocr](evidence/ocr/) | 28 |
| [privacy](evidence/privacy/) | 13 |
| [runtime](evidence/runtime/) | 16 |
| [security](evidence/security/) | 9 |

## Documentation Maintenance

- Keep implementation status in `IMPLEMENTATION_PROGRESS.md`.
- Store component documentation in its corresponding directory.
- Preserve historical evidence and acceptance decisions.
- Keep technical closure separate from formal acceptance.
- Update references when documentation paths change.

## Previous File Locations

The following index maps the original documentation and
evidence paths to their current locations.

| Previous path | Current path |
| --- | --- |
| `AGENT_ERROR_HANDLING.md` | [components/agents/AGENT_ERROR_HANDLING.md](components/agents/AGENT_ERROR_HANDLING.md) |
| `BACKEND_INTEGRATION_GUIDE.md` | [integration/BACKEND_INTEGRATION_GUIDE.md](integration/BACKEND_INTEGRATION_GUIDE.md) |
| `BD-95_DS_INTEGRATION_REPORT.md` | [security/BD-95_DS_INTEGRATION_REPORT.md](security/BD-95_DS_INTEGRATION_REPORT.md) |
| `BILINGUAL_BENCHMARK.md` | [benchmarks/BILINGUAL_BENCHMARK.md](benchmarks/BILINGUAL_BENCHMARK.md) |
| `CI_TESTS.md` | [testing/CI_TESTS.md](testing/CI_TESTS.md) |
| `DE-T-032_DS_REVIEW_PROTOCOL.md` | [integration/DE-T-032_DS_REVIEW_PROTOCOL.md](integration/DE-T-032_DS_REVIEW_PROTOCOL.md) |
| `DS-T-001_CONTRACT_REVIEW.md` | [contracts/DS-T-001_CONTRACT_REVIEW.md](contracts/DS-T-001_CONTRACT_REVIEW.md) |
| `DS-T-002_BACKEND_HANDOFF.md` | [integration/DS-T-002_BACKEND_HANDOFF.md](integration/DS-T-002_BACKEND_HANDOFF.md) |
| `DS-T-002_FINAL_CLOSURE_REPORT.md` | [closure-reports/DS-T-002_FINAL_CLOSURE_REPORT.md](closure-reports/DS-T-002_FINAL_CLOSURE_REPORT.md) |
| `DS-T-003_FINAL_CLOSURE_REPORT.md` | [closure-reports/DS-T-003_FINAL_CLOSURE_REPORT.md](closure-reports/DS-T-003_FINAL_CLOSURE_REPORT.md) |
| `DS-T-004_CLOSURE_REVIEW.md` | [closure-reports/DS-T-004_CLOSURE_REVIEW.md](closure-reports/DS-T-004_CLOSURE_REVIEW.md) |
| `DS-T-005_ACCEPTANCE_REVIEW.md` | [closure-reports/DS-T-005_ACCEPTANCE_REVIEW.md](closure-reports/DS-T-005_ACCEPTANCE_REVIEW.md) |
| `DS-T-006_ACCEPTANCE_REVIEW.md` | [closure-reports/DS-T-006_ACCEPTANCE_REVIEW.md](closure-reports/DS-T-006_ACCEPTANCE_REVIEW.md) |
| `DS-T-007_INTEGRATION_REVIEW.md` | [closure-reports/DS-T-007_INTEGRATION_REVIEW.md](closure-reports/DS-T-007_INTEGRATION_REVIEW.md) |
| `DS-T-008_ACCEPTANCE_REVIEW.md` | [closure-reports/DS-T-008_ACCEPTANCE_REVIEW.md](closure-reports/DS-T-008_ACCEPTANCE_REVIEW.md) |
| `DS-T-009_ACCEPTANCE_REVIEW.md` | [closure-reports/DS-T-009_ACCEPTANCE_REVIEW.md](closure-reports/DS-T-009_ACCEPTANCE_REVIEW.md) |
| `DS-T-010_ACCEPTANCE_REVIEW.md` | [closure-reports/DS-T-010_ACCEPTANCE_REVIEW.md](closure-reports/DS-T-010_ACCEPTANCE_REVIEW.md) |
| `DS-T-011_ACCEPTANCE_REVIEW.md` | [closure-reports/DS-T-011_ACCEPTANCE_REVIEW.md](closure-reports/DS-T-011_ACCEPTANCE_REVIEW.md) |
| `DS-T-012_ACCEPTANCE_REVIEW.md` | [closure-reports/DS-T-012_ACCEPTANCE_REVIEW.md](closure-reports/DS-T-012_ACCEPTANCE_REVIEW.md) |
| `DS-T-013_ACCEPTANCE_REVIEW.md` | [closure-reports/DS-T-013_ACCEPTANCE_REVIEW.md](closure-reports/DS-T-013_ACCEPTANCE_REVIEW.md) |
| `DS-T-014_CLOSURE_REVIEW.md` | [closure-reports/DS-T-014_CLOSURE_REVIEW.md](closure-reports/DS-T-014_CLOSURE_REVIEW.md) |
| `DS-T-014_OCR_EVALUATION_REPORT.md` | [benchmarks/DS-T-014_OCR_EVALUATION_REPORT.md](benchmarks/DS-T-014_OCR_EVALUATION_REPORT.md) |
| `DS-T-017_CONTRACT_COMPATIBILITY.md` | [contracts/DS-T-017_CONTRACT_COMPATIBILITY.md](contracts/DS-T-017_CONTRACT_COMPATIBILITY.md) |
| `EMBEDDINGS_CONFIG.md` | [components/retrieval/EMBEDDINGS_CONFIG.md](components/retrieval/EMBEDDINGS_CONFIG.md) |
| `FACT_RESEARCHER.md` | [components/agents/FACT_RESEARCHER.md](components/agents/FACT_RESEARCHER.md) |
| `FETCH_REJECTIONS.md` | [components/fetcher/FETCH_REJECTIONS.md](components/fetcher/FETCH_REJECTIONS.md) |
| `G9_DS_DEPLOYMENT_HANDOFF.md` | [deployment/G9_DS_DEPLOYMENT_HANDOFF.md](deployment/G9_DS_DEPLOYMENT_HANDOFF.md) |
| `H01_KNOWN_PII_GAPS.md` | [security/H01_KNOWN_PII_GAPS.md](security/H01_KNOWN_PII_GAPS.md) |
| `LINK_CHECKER.md` | [components/agents/LINK_CHECKER.md](components/agents/LINK_CHECKER.md) |
| `LLM_ADAPTER.md` | [components/llm/LLM_ADAPTER.md](components/llm/LLM_ADAPTER.md) |
| `LOCAL_OCR.md` | [components/ocr/LOCAL_OCR.md](components/ocr/LOCAL_OCR.md) |
| `LOGGING_POLICY.md` | [security/LOGGING_POLICY.md](security/LOGGING_POLICY.md) |
| `MESSAGE_ANALYZER.md` | [components/agents/MESSAGE_ANALYZER.md](components/agents/MESSAGE_ANALYZER.md) |
| `OCR_BENCHMARK.md` | [benchmarks/OCR_BENCHMARK.md](benchmarks/OCR_BENCHMARK.md) |
| `OCR_LICENSE_REVIEW.md` | [security/OCR_LICENSE_REVIEW.md](security/OCR_LICENSE_REVIEW.md) |
| `OCR_PII_FINDINGS.md` | [security/OCR_PII_FINDINGS.md](security/OCR_PII_FINDINGS.md) |
| `ORCHESTRATOR.md` | [architecture/ORCHESTRATOR.md](architecture/ORCHESTRATOR.md) |
| `PRIVACY_DISPOSITION_REGISTER.md` | [security/PRIVACY_DISPOSITION_REGISTER.md](security/PRIVACY_DISPOSITION_REGISTER.md) |
| `PROMPT_REGISTRY.md` | [components/llm/PROMPT_REGISTRY.md](components/llm/PROMPT_REGISTRY.md) |
| `RESPONSE_ASSEMBLY.md` | [architecture/RESPONSE_ASSEMBLY.md](architecture/RESPONSE_ASSEMBLY.md) |
| `RETRIEVAL.md` | [components/retrieval/RETRIEVAL.md](components/retrieval/RETRIEVAL.md) |
| `RETRIEVAL_SOURCES.md` | [components/retrieval/RETRIEVAL_SOURCES.md](components/retrieval/RETRIEVAL_SOURCES.md) |
| `SAFE_URL_FETCHER.md` | [components/fetcher/SAFE_URL_FETCHER.md](components/fetcher/SAFE_URL_FETCHER.md) |
| `VERDICT_WRITER.md` | [components/agents/VERDICT_WRITER.md](components/agents/VERDICT_WRITER.md) |
| `evidence/bd95-all-unicode-regression-summary.txt` | [evidence/privacy/bd95-all-unicode-regression-summary.txt](evidence/privacy/bd95-all-unicode-regression-summary.txt) |
| `evidence/bd95-final-regression.log` | [evidence/privacy/bd95-final-regression.log](evidence/privacy/bd95-final-regression.log) |
| `evidence/bd95-ocr-privacy-summary.json` | [evidence/privacy/bd95-ocr-privacy-summary.json](evidence/privacy/bd95-ocr-privacy-summary.json) |
| `evidence/bd95-rlm-regression-summary.txt` | [evidence/privacy/bd95-rlm-regression-summary.txt](evidence/privacy/bd95-rlm-regression-summary.txt) |
| `evidence/bge-m3-acquisition.log` | [evidence/embeddings/bge-m3-acquisition.log](evidence/embeddings/bge-m3-acquisition.log) |
| `evidence/bge-m3-adapter.log` | [evidence/embeddings/bge-m3-adapter.log](evidence/embeddings/bge-m3-adapter.log) |
| `evidence/bge-m3-benchmark.log` | [evidence/embeddings/bge-m3-benchmark.log](evidence/embeddings/bge-m3-benchmark.log) |
| `evidence/bge-m3-candidate-inspection.log` | [evidence/embeddings/bge-m3-candidate-inspection.log](evidence/embeddings/bge-m3-candidate-inspection.log) |
| `evidence/bge-m3-cpu-benchmark.md` | [evidence/embeddings/bge-m3-cpu-benchmark.md](evidence/embeddings/bge-m3-cpu-benchmark.md) |
| `evidence/bge-m3-cpu-dependencies.log` | [evidence/embeddings/bge-m3-cpu-dependencies.log](evidence/embeddings/bge-m3-cpu-dependencies.log) |
| `evidence/bge-m3-real-inference.log` | [evidence/embeddings/bge-m3-real-inference.log](evidence/embeddings/bge-m3-real-inference.log) |
| `evidence/bilingual-offline-benchmark.json` | [evidence/benchmarks/bilingual-offline-benchmark.json](evidence/benchmarks/bilingual-offline-benchmark.json) |
| `evidence/component-counters.log` | [evidence/runtime/component-counters.log](evidence/runtime/component-counters.log) |
| `evidence/component-instrumentation.log` | [evidence/runtime/component-instrumentation.log](evidence/runtime/component-instrumentation.log) |
| `evidence/ds-checksum-verification.log` | [evidence/runtime/ds-checksum-verification.log](evidence/runtime/ds-checksum-verification.log) |
| `evidence/ds-combined-runtime-benchmark.log` | [evidence/runtime/ds-combined-runtime-benchmark.log](evidence/runtime/ds-combined-runtime-benchmark.log) |
| `evidence/ds-combined-runtime-initial-failure.log` | [evidence/runtime/ds-combined-runtime-initial-failure.log](evidence/runtime/ds-combined-runtime-initial-failure.log) |
| `evidence/ds-critical-review.log` | [evidence/security/ds-critical-review.log](evidence/security/ds-critical-review.log) |
| `evidence/ds-dependency-audit.log` | [evidence/security/ds-dependency-audit.log](evidence/security/ds-dependency-audit.log) |
| `evidence/ds-external-privacy-regression.log` | [evidence/privacy/ds-external-privacy-regression.log](evidence/privacy/ds-external-privacy-regression.log) |
| `evidence/ds-final-asset-hardening.log` | [evidence/security/ds-final-asset-hardening.log](evidence/security/ds-final-asset-hardening.log) |
| `evidence/ds-final-external-unicode.log` | [evidence/privacy/ds-final-external-unicode.log](evidence/privacy/ds-final-external-unicode.log) |
| `evidence/ds-final-real-model.log` | [evidence/models/ds-final-real-model.log](evidence/models/ds-final-real-model.log) |
| `evidence/ds-final-regression.log` | [evidence/ci/ds-final-regression.log](evidence/ci/ds-final-regression.log) |
| `evidence/ds-final-runtime-regression.log` | [evidence/ci/ds-final-runtime-regression.log](evidence/ci/ds-final-runtime-regression.log) |
| `evidence/ds-g9-deployment-summary.txt` | [evidence/deployment/ds-g9-deployment-summary.txt](evidence/deployment/ds-g9-deployment-summary.txt) |
| `evidence/ds-h06-combined-tests.log` | [evidence/ocr/ds-h06-combined-tests.log](evidence/ocr/ds-h06-combined-tests.log) |
| `evidence/ds-h06-image-boundaries.log` | [evidence/ocr/ds-h06-image-boundaries.log](evidence/ocr/ds-h06-image-boundaries.log) |
| `evidence/ds-new-ci-verification.log` | [evidence/ci/ds-new-ci-verification.log](evidence/ci/ds-new-ci-verification.log) |
| `evidence/ds-ocr-baseline.log` | [evidence/ocr/ds-ocr-baseline.log](evidence/ocr/ds-ocr-baseline.log) |
| `evidence/ds-ocr-config-comparison-verified.log` | [evidence/ocr/ds-ocr-config-comparison-verified.log](evidence/ocr/ds-ocr-config-comparison-verified.log) |
| `evidence/ds-ocr-config-comparison.log` | [evidence/ocr/ds-ocr-config-comparison.log](evidence/ocr/ds-ocr-config-comparison.log) |
| `evidence/ds-ocr-diagnostics.log` | [evidence/ocr/ds-ocr-diagnostics.log](evidence/ocr/ds-ocr-diagnostics.log) |
| `evidence/ds-ocr-fallback-invalid-import.log` | [evidence/ocr/ds-ocr-fallback-invalid-import.log](evidence/ocr/ds-ocr-fallback-invalid-import.log) |
| `evidence/ds-ocr-fallback-verified.log` | [evidence/ocr/ds-ocr-fallback-verified.log](evidence/ocr/ds-ocr-fallback-verified.log) |
| `evidence/ds-ocr-fixture-diagnosis.log` | [evidence/ocr/ds-ocr-fixture-diagnosis.log](evidence/ocr/ds-ocr-fixture-diagnosis.log) |
| `evidence/ds-ocr-language-isolation-verified.log` | [evidence/ocr/ds-ocr-language-isolation-verified.log](evidence/ocr/ds-ocr-language-isolation-verified.log) |
| `evidence/ds-ocr-language-isolation.log` | [evidence/ocr/ds-ocr-language-isolation.log](evidence/ocr/ds-ocr-language-isolation.log) |
| `evidence/ds-ocr-layout-baseline.log` | [evidence/ocr/ds-ocr-layout-baseline.log](evidence/ocr/ds-ocr-layout-baseline.log) |
| `evidence/ds-ocr-layout-best.log` | [evidence/ocr/ds-ocr-layout-best.log](evidence/ocr/ds-ocr-layout-best.log) |
| `evidence/ds-ocr-preprocessing-verified.log` | [evidence/ocr/ds-ocr-preprocessing-verified.log](evidence/ocr/ds-ocr-preprocessing-verified.log) |
| `evidence/ds-ocr-preprocessing.log` | [evidence/ocr/ds-ocr-preprocessing.log](evidence/ocr/ds-ocr-preprocessing.log) |
| `evidence/ds-ocr-privacy-http.log` | [evidence/privacy/ds-ocr-privacy-http.log](evidence/privacy/ds-ocr-privacy-http.log) |
| `evidence/ds-ocr-privacy-pipeline.log` | [evidence/privacy/ds-ocr-privacy-pipeline.log](evidence/privacy/ds-ocr-privacy-pipeline.log) |
| `evidence/ds-ocr-regression-baseline.log` | [evidence/ocr/ds-ocr-regression-baseline.log](evidence/ocr/ds-ocr-regression-baseline.log) |
| `evidence/ds-ocr-regression-best.log` | [evidence/ocr/ds-ocr-regression-best.log](evidence/ocr/ds-ocr-regression-best.log) |
| `evidence/ds-ocr-representative-summary.json` | [evidence/ocr/ds-ocr-representative-summary.json](evidence/ocr/ds-ocr-representative-summary.json) |
| `evidence/ds-ocr-representative.log` | [evidence/ocr/ds-ocr-representative.log](evidence/ocr/ds-ocr-representative.log) |
| `evidence/ds-ocr-runtime-privacy.log` | [evidence/privacy/ds-ocr-runtime-privacy.log](evidence/privacy/ds-ocr-runtime-privacy.log) |
| `evidence/ds-ocr-tessdata-best.log` | [evidence/ocr/ds-ocr-tessdata-best.log](evidence/ocr/ds-ocr-tessdata-best.log) |
| `evidence/ds-ocr-validation-baseline.log` | [evidence/ocr/ds-ocr-validation-baseline.log](evidence/ocr/ds-ocr-validation-baseline.log) |
| `evidence/ds-ocr-validation-best.log` | [evidence/ocr/ds-ocr-validation-best.log](evidence/ocr/ds-ocr-validation-best.log) |
| `evidence/ds-os-remediation.log` | [evidence/security/ds-os-remediation.log](evidence/security/ds-os-remediation.log) |
| `evidence/ds-os-security-audit.log` | [evidence/security/ds-os-security-audit.log](evidence/security/ds-os-security-audit.log) |
| `evidence/ds-pillow-impact.log` | [evidence/security/ds-pillow-impact.log](evidence/security/ds-pillow-impact.log) |
| `evidence/ds-post-remediation.log` | [evidence/security/ds-post-remediation.log](evidence/security/ds-post-remediation.log) |
| `evidence/ds-security-preflight.log` | [evidence/security/ds-security-preflight.log](evidence/security/ds-security-preflight.log) |
| `evidence/ds-shared-pii-unicode.log` | [evidence/privacy/ds-shared-pii-unicode.log](evidence/privacy/ds-shared-pii-unicode.log) |
| `evidence/ds-t-002-final-closure-summary.txt` | [evidence/closure/ds-t-002-final-closure-summary.txt](evidence/closure/ds-t-002-final-closure-summary.txt) |
| `evidence/ds-t-003-final-closure-summary.txt` | [evidence/closure/ds-t-003-final-closure-summary.txt](evidence/closure/ds-t-003-final-closure-summary.txt) |
| `evidence/ds-t-004-closure-summary.txt` | [evidence/closure/ds-t-004-closure-summary.txt](evidence/closure/ds-t-004-closure-summary.txt) |
| `evidence/ds-t-005-006-acceptance-summary.txt` | [evidence/closure/ds-t-005-006-acceptance-summary.txt](evidence/closure/ds-t-005-006-acceptance-summary.txt) |
| `evidence/ds-t-007-real-embedding-verification.log` | [evidence/closure/ds-t-007-real-embedding-verification.log](evidence/closure/ds-t-007-real-embedding-verification.log) |
| `evidence/ds-t-008-009-acceptance-summary.txt` | [evidence/closure/ds-t-008-009-acceptance-summary.txt](evidence/closure/ds-t-008-009-acceptance-summary.txt) |
| `evidence/ds-t-010-013-acceptance-summary.txt` | [evidence/closure/ds-t-010-013-acceptance-summary.txt](evidence/closure/ds-t-010-013-acceptance-summary.txt) |
| `evidence/ds-t-014-final-verification-summary.txt` | [evidence/closure/ds-t-014-final-verification-summary.txt](evidence/closure/ds-t-014-final-verification-summary.txt) |
| `evidence/ds-tiff-regression.log` | [evidence/ocr/ds-tiff-regression.log](evidence/ocr/ds-tiff-regression.log) |
| `evidence/ds-unicode-privacy.log` | [evidence/privacy/ds-unicode-privacy.log](evidence/privacy/ds-unicode-privacy.log) |
| `evidence/ds-unified-runtime.log` | [evidence/runtime/ds-unified-runtime.log](evidence/runtime/ds-unified-runtime.log) |
| `evidence/embedding-loader.log` | [evidence/embeddings/embedding-loader.log](evidence/embeddings/embedding-loader.log) |
| `evidence/fetch-models-cli.log` | [evidence/models/fetch-models-cli.log](evidence/models/fetch-models-cli.log) |
| `evidence/invalid-model-startup.log` | [evidence/models/invalid-model-startup.log](evidence/models/invalid-model-startup.log) |
| `evidence/model-acquisition.log` | [evidence/models/model-acquisition.log](evidence/models/model-acquisition.log) |
| `evidence/model-asset-integrity.log` | [evidence/models/model-asset-integrity.log](evidence/models/model-asset-integrity.log) |
| `evidence/model-assets-validation.log` | [evidence/models/model-assets-validation.log](evidence/models/model-assets-validation.log) |
| `evidence/model-download.log` | [evidence/models/model-download.log](evidence/models/model-download.log) |
| `evidence/model-http-shutdown.log` | [evidence/models/model-http-shutdown.log](evidence/models/model-http-shutdown.log) |
| `evidence/model-lifecycle.log` | [evidence/models/model-lifecycle.log](evidence/models/model-lifecycle.log) |
| `evidence/model-quality-review-ci.log` | [evidence/ci/model-quality-review-ci.log](evidence/ci/model-quality-review-ci.log) |
| `evidence/model-service-build.log` | [evidence/models/model-service-build.log](evidence/models/model-service-build.log) |
| `evidence/model-startup.log` | [evidence/models/model-startup.log](evidence/models/model-startup.log) |
| `evidence/models-runtime-integration.log` | [evidence/models/models-runtime-integration.log](evidence/models/models-runtime-integration.log) |
| `evidence/models-runtime.log` | [evidence/models/models-runtime.log](evidence/models/models-runtime.log) |
| `evidence/observability-full-ci.log` | [evidence/ci/observability-full-ci.log](evidence/ci/observability-full-ci.log) |
| `evidence/ocr-apache-2.0.txt` | [evidence/ocr/ocr-apache-2.0.txt](evidence/ocr/ocr-apache-2.0.txt) |
| `evidence/ocr-assets.log` | [evidence/ocr/ocr-assets.log](evidence/ocr/ocr-assets.log) |
| `evidence/ocr-initialization.log` | [evidence/ocr/ocr-initialization.log](evidence/ocr/ocr-initialization.log) |
| `evidence/ocr-package-licenses.txt` | [evidence/ocr/ocr-package-licenses.txt](evidence/ocr/ocr-package-licenses.txt) |
| `evidence/ocr-volume.log` | [evidence/ocr/ocr-volume.log](evidence/ocr/ocr-volume.log) |
| `evidence/real-model-service.log` | [evidence/runtime/real-model-service.log](evidence/runtime/real-model-service.log) |
| `evidence/real-unified-init.log` | [evidence/runtime/real-unified-init.log](evidence/runtime/real-unified-init.log) |
| `evidence/real-uvicorn.log` | [evidence/runtime/real-uvicorn.log](evidence/runtime/real-uvicorn.log) |
| `evidence/runtime-concurrent-ocr.log` | [evidence/runtime/runtime-concurrent-ocr.log](evidence/runtime/runtime-concurrent-ocr.log) |
| `evidence/runtime-container-security.log` | [evidence/security/runtime-container-security.log](evidence/security/runtime-container-security.log) |
| `evidence/runtime-final-ci.log` | [evidence/ci/runtime-final-ci.log](evidence/ci/runtime-final-ci.log) |
| `evidence/runtime-final-smoke.log` | [evidence/runtime/runtime-final-smoke.log](evidence/runtime/runtime-final-smoke.log) |
| `evidence/runtime-fragmented-upload.log` | [evidence/runtime/runtime-fragmented-upload.log](evidence/runtime/runtime-fragmented-upload.log) |
| `evidence/runtime-network-bilingual.log` | [evidence/runtime/runtime-network-bilingual.log](evidence/runtime/runtime-network-bilingual.log) |
| `evidence/runtime-network-single.log` | [evidence/runtime/runtime-network-single.log](evidence/runtime/runtime-network-single.log) |
| `evidence/runtime-observability.log` | [evidence/runtime/runtime-observability.log](evidence/runtime/runtime-observability.log) |
| `evidence/runtime-ocr-http.log` | [evidence/runtime/runtime-ocr-http.log](evidence/runtime/runtime-ocr-http.log) |
| `evidence/shared-pii-integration.log` | [evidence/privacy/shared-pii-integration.log](evidence/privacy/shared-pii-integration.log) |
| `evidence/shared-pii-runtime.log` | [evidence/privacy/shared-pii-runtime.log](evidence/privacy/shared-pii-runtime.log) |
| `evidence/tokenizer-compatibility.log` | [evidence/embeddings/tokenizer-compatibility.log](evidence/embeddings/tokenizer-compatibility.log) |
| `evidence/tokenizer-fix.log` | [evidence/embeddings/tokenizer-fix.log](evidence/embeddings/tokenizer-fix.log) |
| `evidence/unified-model-cli.log` | [evidence/models/unified-model-cli.log](evidence/models/unified-model-cli.log) |
