# Rasid | راصد — Data Track Design and Architecture

## 1. Document Data and Authority Limits

| Field | Value |
|---|---|
| Version/update | 1.2 / 2026-12-20 |
| Status | `ARCHITECTURALLY_SPECIFIED`; the 2026-11-03 workspace had no implementation evidence; the 2026-12-17 official repository inspection found Backend and AI implementation outside DE ownership and no DE implementation artifacts (task §8); re-verified 2026-12-20 (`backend/` solution and `ai/` implementation present, `data-platform/` and `contracts/pii/` absent) |
| Binding sources | `Rasid-Architecture-v1.0-Final.md`, `Rasid-Team-Decisions-Register.md` |
| Supplementary sources | `Rasid-Backend-Master-Spec.md` v1.2.2 (at `docs/backend/`, dated 2026-12-18, verified 2026-12-20) and `Rasid-Backend-Requests-to-DE-and-DS.md` (expected under `docs/backend/`; not present in the repository — first recorded 2026-12-17, re-verified 2026-12-20 (`NOT_FOUND` on `origin/main`) — content/version `NOT_VERIFIED`, not reconstructed) — supplementary integration inputs; they do not change decisions 1–43; on conflict the architecture prevails |
| Ownership scope | Data Engineering only |

The original architecture is the first reference, and the team register is supplementary to it and does not turn a recommendation or proposal into an approval. The word `APPROVED` below means an architectural decision 1–43; `MANDATORY_SECURITY_REQUIREMENT` is for H-01/H-05; everything else keeps its explicit status. The inventory dated 2026-11-03 showed only six Markdown documents before the organization; there were no application, Docker, tests, or CI files in this scope. The external status is `NOT_VERIFIED`; re-inspect before implementation. The supplementary Backend inputs are integration inputs; the decisions of Backend 1 (B1) recorded in this document carry the status `B1_PROPOSED_PENDING_TEAM_REVIEW` (official team approval = X-12, still pending) and are never written as `APPROVED`. Binding links: [the architecture](../../docs/Rasid-Architecture-v1.0-Final.md) and [the team register](../../docs/Rasid-Team-Decisions-Register.md). Re-inspection 2026-12-17: the binding sources are at `docs/` (the links above are corrected accordingly); the official repository root is `D:\Rasid` on branch `main` at commit `b0b3e4cc0866d2d3ac0b56a618f165ef0bbccdc3` with a clean tracked working tree; the supplementary Master Spec is v1.2.1 at `docs/backend/`; the Requests document is absent (`NOT_VERIFIED`, not reconstructed); the 2026-11-03 inventory above remains historical. Re-inspection 2026-12-19: the supplementary Master Spec is now v1.2.2 (dated 2026-12-18, adding BD-90..93 in §3.9; verified 2026-12-19); HEAD `1e4fb55d5b7b383d588c4dbb90c0e9c1f7bf7dca` with a clean tracked working tree (fetch only, 0 ahead / 0 behind `origin/main`); the Requests document remains absent (`NOT_VERIFIED`, not reconstructed); the 2026-12-17 record above remains historical. Re-inspection 2026-12-20: `git fetch origin` only (no pull or branch change) — local HEAD `1e4fb55d5b7b383d588c4dbb90c0e9c1f7bf7dca` is 0 ahead / 32 behind `origin/main` `a14443a62fa1dc23dc4a2f5bce0e0824707010f3`, and the 32 new commits touch only `docs/data-science/*` and `ai/*` (DS track); the two binding sources, the Master Spec (still v1.2.2), and the Implementation Reference are byte-identical to the 2026-12-19 record (blobs `4ee9db14…`, `3c8f00c1…`, `f77b0445…`, `ad2f09a9…`); the Requests document remains absent (`NOT_FOUND` on `origin/main`, not reconstructed); the 2026-12-19 record above remains historical.

## 2. Full Architecture Overview

### 2.1 Boundaries and Principles

DE owns data preparation, Qdrant, pipelines, and aggregation, and DS owns inference, RAG, LLM/OCR, baselines/prompts training, and evaluation. Backend owns APIs/SQL schema/Reports; Backend 2 owns root Compose and CI. No ownership is transferred because of an integration approval. Principles: a documented source, test separation, immutable versions, least privilege, deterministic transforms, and proof before activation.

```mermaid
flowchart LR
  S[Accepted Arabic sources] --> P[Cleaning, scrub, and claim split]
  P --> T[Independent Test Set path]
  T --> F[freeze manifests and hashes outside the knowledge index]
  P --> B[KB, baseline, or prompt build data]
  F -->|comparison only, no content for the build| G{Leakage-prevention gate before the build}
  B --> G
  G -->|KB only| V[payload and knowledge embedding]
  V --> W[rasid-pipelines writer]
  W --> C[candidate collection]
  C --> A{verification, measurement, and alias decision}
  A --> CA[claims_current]
  AI[rasid-ai reader] --> CA
  G -->|baseline and prompt artifacts only| DS[Data Scientist]
  H{H-04 approved and contract published} --> R[Backend accepted API]
  R --> RS[second scrub and quality]
  RS --> G
  PF[Prefect wrapper] --> W
  PF --> PG[(PostgreSQL metadata only)]
  SQL[(ScanTrendFacts SELECT)] --> AG[UTC transaction aggregation]
  AG --> TC[(the two aggregate tables only)]
  TC --> API[Backend 2 API and k suppression] --> UI[React 2]
```

There is no arrow from a Test Set to knowledge embedding, Qdrant, or baseline/prompts. Creating temporary embeddings for similarity checking/query evaluation within an isolated evaluation scope does not permit indexing a Test Set in the knowledge base. Comparison data does not become build outputs. The initial candidate preparation before the final evaluation is explained in §9 and does not wait for the final approval of the model.

### 2.2 Storage and Ownership Architecture

| Asset | Owner/access | Rule |
|---|---|---|
| SQL Server | Backend 1/2; DE least-privilege | We read `ScanTrendFacts` only; we write aggregates only; no Reports/`ScanJobs`/`TrendIngestionLedger`. |
| PostgreSQL 16 | DE for Prefect only | Orchestrator metadata only, no application data. |
| Qdrant | DE owns the service and its administration | `rasid-pipelines` writer/collection/alias; `rasid-ai` reader/search; no .NET or client direct access. |
| dataset files | DE | Outside Git; copies and protection per a storage arrangement approved later. |
| manifests/hashes | DE | In Git; Decision 34 makes DVC optional; the B/DE section specifies not using it in v1. |
| `rasid-models` volume | DE verifies the licence and the commit (DE-T-063); the `ai/scripts/fetch_models` script is DS's; the wiring of `rasid-models-init` in Compose is Backend 2's | `HF_HOME=/models`, read-only on `rasid-ai` and `rasid-pipelines`, and both are offline (`HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`); filled once by the `rasid-models-init` step (profile `ai`, internet and `rw` once); weights are not merged into the image (C-DE-12; B1: BD-88, REQ-DE-23). |
| Staging copy of ingested reports | DE (`rasid-pipelines`) | A versioned copy of the report text used to rebuild the collection (because `GET accepted` does not return an ingested report again); deleted together with its Qdrant point on a `404` from `Ingested`; no retention period or TTL is defined for it; no text in logs; user consent must cover the report entering a dataset (X-05, owned by UX) (C-DE-22; B1: REQ-DE-11). |

## 3. Components Architecture

| Component | Purpose/inputs/outputs | Constraints and errors/acceptance evidence |
|---|---|---|
| Source Registry | Records metadata and approval evidence for a candidate source; outputs a buildable source status. | Any unproven license/provenance/scrub = excluded; a complete record. |
| Dataset Ingestion | Turns an accepted source into a controlled raw input. | No URL/license assumption; stops on a download/schema failure with evidence. |
| Cleaning & Normalization | Arabic digits/diacritics/tatweel and the cleaned text. | Deterministic/versioned transformations; raw PII does not enter logs. |
| Validation | schema, fields, language, origin, license, labels, scrub. | A build-blocking gate; a validation report. |
| Versioning | Links outputs to dataset/version/manifest/hashes/sources. | No overwrite; hash verification. |
| Duplicate Detection | exact normalized, then n-gram, then embedding cosine. | The threshold `>=0.90` is a temporary heuristic; real calibration with ≥95% recall in the sample. |
| Test Set Management | `test_open`/`test_egy` and freeze/split/leakage. | Read-only mount when Compose exists; the build fails on overlap. |
| PII patterns/tests | Shared patterns and `input -> expected` cases. | A common regex subset; Backend 2 verifies .NET/Python parity in CI. |
| Qdrant Payload | Builds the DE-owned schema before vector/upsert. | field/sourceType validation; URL/title restrictions. |
| Embedding Config | A read-only config for the model/vector/collection. | No model/alias change without evaluation/decision. |
| Qdrant Ingestion | create collection/upsert/alias/rebuild. | A vector mismatch or Qdrant unavailable stops the build/alias switch. |
| `rasid-kb-init` | A DE one-shot component on the `ai` profile: creates the collection `claims_v1_<modelSlug>` (per `embeddings.json`) and the `claims_current` alias only when absent; `rasid-ai` waits for it (`service_completed_successfully`) so that an empty Qdrant does not leave `rasid-ai` `degraded`. | Idempotent; creates only on an empty candidate collection free of test data and labeled "non-production candidate"; NEVER moves an existing alias; every production promotion stays DE-T-064; the exception is logged in §18.4 (C-DE-11; B1: BD-87, REQ-DE-22/27). |
| Model Assets | The `rasid-models` volume (`HF_HOME=/models`): weights fetched once by `rasid-models-init` (the `ai/scripts/fetch_models` script is DS's, covering all assets — embeddings + OCR engine assets — with a pinned revision per model). | Read-only and offline (`HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`) on `rasid-ai` and `rasid-pipelines`; the `rasid-ai` root filesystem is `read_only: true` with `tmpfs` write paths (Compose wiring: Backend 2); weights are not merged into the image; DE verifies only the licence and the commit (DE-T-063) (C-DE-12; B1: BD-88, REQ-DE-23). |
| Prefect Orchestration | Wraps Python functions and manages runs/logging. | No business logic inside the flow only; a PG failure is visible and recoverable. |
| Accepted Report Ingestion | GET internal (limit/FIFO, repeated until empty under a per-cycle iteration cap) → second scrub, quality, and leakage → Qdrant + staging copy → POST outcome. | H-04 `RECOMMENDED_PENDING_TEAM_APPROVAL`; no SQL Reports direct; a permanent rejection = `Discarded`, a transient failure = no outcome; a `404` on `Ingested` = delete the point and the staging copy (C-DE-17..22; the B1 values are `B1_PROPOSED_PENDING_TEAM_REVIEW`). |
| Trend Aggregation | facts → daily tables, UTC/shorteners/k evidence. One transaction per day covers both tables; rebuilds the last two UTC days every 15 minutes (an initial B1 value) with a one-time backfill `--from/--to`; reconciliation against `ScanTrendFacts` directly. | A `DELETE + INSERT` transaction; no facts modification and no identifiers; `shorteners.vN` is recorded in every run, and a version change triggers a backfill of the whole window (C-DE-30..32, 34; the B1 values are `B1_PROPOSED_PENDING_TEAM_REVIEW`). |
| Data Quality Monitoring | Stores gates/counts/anomalies/version evidence. | No invented SLA/retry values; logs without PII. |

## 4. Data Flows and Preventive Gates

### 4.1 FLOW A — Building the Knowledge Base

```mermaid
flowchart TD
  S[Licensed, documented, human-written Arabic source with scrub] --> P[Cleaning, normalization, and label check]
  P --> D[Claim split and exact duplicate check]
  T[All manifests of the frozen test versions] --> L{hash integrity and exact, n-gram, and embedding leakage}
  D --> L
  L -->|failure or a required manifest missing| X[Stop before producing the knowledge embeddings or upsert]
  L -->|success with evidence| M[KB version only, manifest, and SHA-256]
  M --> Q[payload validation]
  Q --> E[embedding with a pinned candidate config]
  E --> C[idempotent upsert into a candidate collection]
  C --> V[validation of counts, payload, and vectors]
  V --> A{alias gate in section 9}
```

DE-T-042 is a precondition of DE-T-080, DE-T-081, and DE-T-090, not a warning after insertion. A candidate is not satisfied by a sourceType list; a partition/manifest free of the test must be proven. An unavailable test_egy stays declared without Egyptian numbers; any later version of it goes through freeze/isolation before use. Known or reserved test data is not used in the other builds.

### 4.2 FLOW B — Accepted Reports After H-04 Only

```mermaid
sequenceDiagram
 participant B as Backend 1 internal API
 participant P as rasid-pipelines
 participant G as Test Set isolation gate
 participant Q as Qdrant candidate/approved collection
 Note over B,Q: Ingestion implementation is blocked until TD-DE-01/H-04 and approval of the contract
 P->>B: GET /internal/reports/accepted?limit= with X-Service-Key, FIFO, X-Pending-Count
 B-->>P: reportId, cleanedText, category only
 P->>P: second scrub, quality, and consent eligibility through the contract
 P->>G: exact/near overlap check against the frozen manifests
 G-->>P: documented success or ingestion blocked
 P->>Q: only after success, stable UUIDv5 and stable datasetVersion, staging written first
 P->>B: POST /internal/reports/{id}/outcome
 Note over P,B: Ingested requires a version, Discarded optional in H-04, a 404 on Ingested deletes the point and the staging copy
```

The approved details of Decision 27 are separate from H-04 in §11. DE does not invent a new consent field in GET; Backend establishes the eligibility of reports through its contract and evidence. A scrub or leakage failure does not pass to Qdrant; the Discarded/reprocessing decision follows the published contract, not an improvised local deletion rule.

B1 values for this flow are recorded as pending inputs (status `B1_PROPOSED_PENDING_TEAM_REVIEW`); H-04 remains `RECOMMENDED_PENDING_TEAM_APPROVAL` and the blocking note above stays in force until H-04 is approved. The call carries `X-Service-Key` and a `limit` (default 100, maximum 500); the batch is FIFO (internal acceptance date, then `Id`) and the `X-Pending-Count` header gives the remainder; the call is repeated until empty under a per-cycle iteration cap set in the configuration (B1 gave no number) (C-DE-17; B1: BD-60, REQ-DE-08). After the second scrub, quality, and the mandatory Test Set leakage check, the point is upserted with `UUIDv5(RasidReportNamespace, reportId)` (C-DE-18). A permanent rejection (scrub/leakage/quality) is reported as `Discarded`; a transient failure (for example Qdrant down) sends no outcome and the report stays for the next cycle; Reports is never modified directly (C-DE-21). On a `404` from an `Ingested` outcome, the Qdrant point and the staging copy are deleted in the same event (C-DE-22). The full outcome table is in §11.2.

### 4.3 FLOW C — Independent Test Sets

```mermaid
flowchart TD
  O[Verified test_open sources] --> P[Preparation, labeling, and scrub]
  E{TD-DE-02 approved protocol before collecting Egyptian data} --> C[Collect test_egy with consent]
  C --> P
  P --> S[claim/fact-check split and partition reservation]
  S --> D[exact and near duplicates against the other uses]
  D --> F[freeze for every version, manifest, SHA-256, counts, and label guide]
  F --> R[read-only test storage]
  R --> EV[isolated evaluation at DS with testSetVersion]
  R --> G[preventive comparison before every build]
```

The two annotators and the resolution of disagreement are part of the recommended protocol TD-DE-02, and are not automatically an approved procedure for every open source. No test_egy collection before the approval of consent, scrub, limited storage, ethics, and labeling. No circular conflict: calibration from separate real pairs with the local candidate DE-T-063 then DE-T-032; freeze DE-T-040 and DE-T-041; the gate DE-T-042; KB DE-T-080; final retrieval evaluation DE-T-061. Calibration does not need the final model or a complete KB.

### 4.4 FLOW D — Trends

```mermaid
flowchart LR
  B[Backend migrations and Completed facts, H-03 before production] --> F[(ScanTrendFacts)]
  F -->|SELECT| G[UTC aggregation, shorteners, and null rules]
  G --> T[DELETE then INSERT in one transaction per day]
  T --> A[(TrendDailyCategoryCounts and TrendDailyDomainCounts)]
  A --> K[Backend 2 sums the period then suppresses topDomains below k]
  K --> R[React 2]
```

The details of nullable category, H-07, and the owner's contract are in §12; DE does not add a schema or an unclassifiedCount API.

Schedule, backfill, and window rebuild (B1 values recorded as initial values, not defaults approved by DE, and to be measured): rebuild the last two UTC days every 15 minutes; do not start before `rasid-api` is healthy (migrations); a one-time backfill command with `--from/--to` for any older days; no deletion of older days (C-DE-31; B1: REQ-DE-18). The shorteners list is versioned as `shorteners.vN` and owned by DE; the version is recorded in every run, and any change of the version triggers a backfill of the whole window; the exclusion happens at aggregation time only (C-DE-32; B1: REQ-DE-19).

### 4.5 FLOW E — Candidate, Evaluation, and Promotion

```mermaid
flowchart LR
  C[DE-T-063 local candidate licence, commit, and config] --> I[DE-T-062 collection preparation]
  I --> B[DE-T-080 KB free of the test]
  B --> E[DE-T-061 DS evaluation and resource comparison]
  E --> F{final DE decision and TD-AI-01 for capacity}
  F --> A[DE-T-064 validation then production alias]
  C --> D[Start DS integration locally conditionally per 35 and 43]
```

The final model decision does not prevent preparing or trying the candidate locally; it does not make DS's start an approved candidate for production. Any shared environment needs a mount/layout from TD-AI-02, and its index data must be free of Test Sets.

## 5. Data Source Governance

### 5.1 Acceptance Cycle

The metadata names below are a proposed local registry design; they do not define new DB columns or APIs. The approval of the source itself follows evidence, not merely the presence of fields.

Source acceptance requires originally human-written Arabic text, a license that permits use with preserved attribution, documented provenance, a successful shared scrub, and suitable quality. Machine-translated or LLM-produced text is not original Arabic material. Any unverified source is excluded from **all** builds, including knowledge/baseline/prompt/test.

| Registry field | Meaning |
|---|---|
| `sourceId`, `sourceName`, `sourceUrl` | Identity and location of the source |
| `license`, `attribution`, `version`, `provenance` | Right of use and the chain of origin |
| `language`, `quality`, `collectionDate` | Suitability, quality, and collection date |
| `status`, `approvalEvidence`, `scrubStatus` | An auditable acceptance gate |

| Candidate | Possible use only | What must be verified | Status |
|---|---|---|---|
| AraFacts | claim/fact-check | claims/sites/source/license/attribution | `NOT_VERIFIED` |
| Matsda2sh (HuggingFace) | possible Egyptian | the displayed description/size, the declared Apache-2.0, the original source rights | `NOT_VERIFIED` |
| AFND | baseline only, not a Test Set | count/origin/declared CC BY 4.0/weak site labels/balance; baseline with a split by source | `NOT_VERIFIED` |
| VERA-ARAB | pending | X redistribution/license/text origin | `NOT_VERIFIED` |
| ASLC-448 | pending | text origin (audio generated), license/sample fit | `NOT_VERIFIED` |
| Arabic SMS collections | pending | availability/license/message origin | `NOT_VERIFIED` |

## 6. Datasets and Test Sets and Their Versions

The separate purposes: KB, baseline data, prompt examples, test_open, test_egy. Every dataset has source evidence, a schema/processing/pattern/config version, a manifest, a SHA-256 for every file, and validation results. **The local names and serialization of manifest fields are proposed until the layout is agreed; no new API/DB schema is approved.** The data is outside Git; manifests/hashes are in Git; DVC is optional in Decision 34; the B/DE section specifies not using it in v1. The choice of storage and backup is DE's, in coordination with Backend 2 for the mounts. The B/DE section specifies a second encrypted copy outside the primary machine at the release of every data version; restic alone is a proposed tool that needs verification and approval, with the location and key storage determined by the owner.

Every version is immutable; changing the content is a new version, with no overwrite. Test Sets are read-only; they are mounted as a separate `:ro` mount (not part of the rw `/data`) and frozen in an isolated step; the actual paths remain TD-AI-02 (C-DE-10; B1: REQ-DE-23). Backend 2 runs in CI `verify-manifests --manifests-only`, which checks the manifest structure, version immutability, the non-duplication of a hash across manifests, and the presence of the leakage-report digest — with no network and no data, and a non-zero exit code on failure. CI does NOT check content overlap, because the data is outside Git (C-DE-08/09; B1: REQ-DE-24, Spec §15.3). `verify-data` (exact + n-gram + embedding + hash recomputation) runs on the machine that holds the data, and its leakage-report digest is pinned in Git (a mandatory item in Backend's definition of done). DE delivers the artifacts and the check tests and does not own the root CI. A hash check does not suffice for near duplicates; exact-normalized, then n-gram, then embedding comparison is required before every build.

The test manifests are created and the partitions are fixed before KB/baselines/prompts. DE-T-042 verifies all the relevant frozen versions, the absence of overlap, and the normalization/calibration version; drift or overlap prevents the build before knowledge embedding or upsert. `--manifests-only` is a CI mode only and is not a replacement for DE-T-042, which still runs before any build and cannot be bypassed (C-DE-08/09). Using test text or embeddings for comparison and evaluation is isolated; entering either into production KB/Qdrant, baseline training, or prompt examples is forbidden. Examples of factual retrieval targets stay outside the knowledge index if they come from a Test Set; the independent embedding evaluation sample is separated from the Test Sets and its purposes are defined before use.

The split is by claim/fact-check, not by article, and includes all near duplicates of the same claim. test_open is minimum 100/target 200 per category, and test_egy is minimum 100/target 150. The categories Scam/Misinformation/Normal are per the contract; H-07 riskLabel and Unsure semantics are not implemented as an approved dataset extension before the contract is issued. No weak site labels in Test Sets; a data shortage shows the actual count/limitation and is not filled by a generator or a translation. Knowledge and training have no artificial balancing; DS owns the class weights in baselines.

TD-DE-02 blocks only the collection of test_egy and the final Egyptian evaluation; test_open can be delivered with disclosure that the Egyptian number is unavailable, without claiming the Egyptian target was achieved. Every evaluation carries a testSetVersion; the headline numbers come from test_egy when a qualified version becomes available. When a later test is issued from unused reports, the usage history and the duplicates are checked and excluded from the other builds before freeze/use; do not assume that changing the manifest alone removes knowledge previously published.

## 7. Quality and Verification Framework

| Stage | Rule/input | Success output | Failure and evidence |
|---|---|---|---|
| 1 Source | registry/evidence | accepted source | exclude + source report, build-blocking |
| 2 Schema | raw record | valid schema | quarantine/error evidence |
| 3 Required fields | normalized record | required values | reject record/build policy recorded |
| 4 Language/origin | source/text evidence | original human Arabic | exclude |
| 5 License | license/attribution | permitted use | exclude |
| 6 PII scrub | text/pattern version | scrubbed content | fail closed where an external boundary applies |
| 7 Normalization | text | deterministic normalized text | stop the affected output |
| 8 Labels | category guide | valid labels | reject/unlabeled report |
| 9 Exact duplicate | normalized corpus | unique record | dedupe/report |
| 10 Near duplicate | n-grams/vectors | calibrated decision | leakage/build failure if Test Set overlap |
| 11 Test leakage | all build inputs | isolated test version | build-blocking |
| 12 Payload | Qdrant record | exact schema/rules | no upsert |
| 13 Embedding | config/vector | compatible vector | no alias switch |
| 14 Pipeline output | artifact/run metadata | complete version evidence | failed run/recovery record |

## 8. Near Duplicates and PII

### 8.1 Calibration and Leakage Prevention

The order is exact after normalization, then n-gram, then cosine with the pinned model. Real pairs near the threshold are labeled from a calibration sample separate from the Test Sets, and a threshold is chosen that achieves ≥95% recall of the real duplicates in the sample. Until then `cosine >= 0.90` is a temporary heuristic that **fails the build when exceeded**; it is not a final criterion. The boundary wording (> or >= at exactly 0.90) is not identical in the source; the conservative ≥ is applied temporarily per the track instructions, and the comparison precision/boundary case is recorded in the calibration without claiming a new approval. No generated pairs to fill the sample. Changing the normalization or the model requires re-verifying calibration/leakage before a new build. The final n-gram values are unspecified; they are chosen and documented by measurement, and no default is invented.

### 8.2 Shared Patterns and Enforcement Responsibilities

DE delivers a versioned patterns file, an input -> expected file, FP/FN cases, and the digit/diacritics/tatweel normalization order. H-01 covers email, phones, ID numbers, accounts, cards, specific addresses, access/refresh tokens, passwords, session identifiers, and every shared pattern. **All phones are removed temporarily** until the distinction between scammer and victim is settled. Test cases do not justify storing real PII; use safe test values for the regex contract, and do not use them as dataset or calibration data.

A common regex subset between Python and .NET without variable-length lookbehind or special flags; Backend 1 applies the initial scrub before storing a report, and Backend 2 runs the parity CI; DE tests Python and reviews the handoff. DS applies the external barrier H-01 inside rasid-ai, and DE does not modify the AI implementation or claim to operate it. The scrub must fail with pii_scrub_failed before an LLM/external embedding, and the failure must not become knowledge, a prompt, or a test example.

Consistent redaction or placeholders exist only within the AI request; any mapping stays in the request memory and is destroyed at its end, and does not reach DE, the client, or the provider, and is not saved on disk/SQL/Qdrant/logs. No raw/pre-scrub or redacted content in logs; the success of the patterns does not claim to detect all PII, and false negatives are reduced without saving additional raw content. Disclosure is at UX/UI/DS/Backend. The local candidate embedding does not call an external embeddings provider, but the data source itself is not exempt from the source scrub.

Specification of the two shared files (B1 values, status `B1_PROPOSED_PENDING_TEAM_REVIEW`; where they differ from the common-subset paragraph above, the narrower rule here prevails, and the difference is logged in §18.4):

- **Format (C-DE-01):** `data-platform/contracts/pii/patterns.json` and `cases.json` (the architectural path is provisional until TD-AI-02; the current local DE working path is `data-engineering/contracts/pii/` — see the 2026-12-20 implementation note below). The shape is `{ "version":"1.1.0", "normalization":["digits_to_ascii","strip_diacritics","strip_tatweel"], "patterns":[ { "id","regex","replacement" } ] }`, and `cases.json` is `[ { "id","input","expected","patternIds" } ]` (B1: REQ-DE-01).
- **No `flags` (C-DE-02):** there is no `flags` field; the only allowed flag is `(?i)` embedded inside the regex (B1: REQ-DE-01/02).
- **Normalization (C-DE-03):** three steps in exactly this order, for detection only: the regex runs on the normalized text, and the replacement is applied to the ORIGINAL text through a mandatory offset map in v1. Alef unification is no longer a normalization step (it is not in Decision 32); it is done inside the regex itself with `[اأإآ]`. Going back to the normalized text instead of the original is a `CHG` and requires team approval (B1: REQ-DE-03, Spec §12.1).
- **Placeholders (C-DE-04):** a fixed list `[EMAIL] [PHONE] [ID] [ACCOUNT] [CARD] [ADDRESS] [TOKEN] [SECRET]`, or others as needed; one placeholder per pattern, without numbering (`[PHONE]`, not `[PHONE_1]`) and without a mapping (B1: REQ-DE-04).
- **Shared regex dialect (C-DE-05):** it must give the same result on .NET (with the `NonBacktracking` option) and on Python `re`. Forbidden: lookahead/lookbehind, backreferences, atomic groups, possessive quantifiers, conditionals, balancing groups, Python-style named groups, any flag other than `(?i)`, `\p{...}`, `\Z`, `$` and `\b` on multiline text, and `\d`/`\s`/`\w` (use explicit ranges such as `[0-9٠-٩۰-۹]`). ReDoS tests are mandatory. Any pattern that needs a forbidden feature is a `CHG` (B1: REQ-DE-02, Spec §12.1).
- **`cases.json` coverage (C-DE-06):** ASCII, Arabic-Indic, and Persian digits (supported per BD-92) with Hindi/Devanagari digits as a known false-negative gap case (BD-92), emoji, unusual spaces, scammer and victim numbers (all phones are redacted in v1), known false-negative cases, and diacritics/tatweel inside numbers (to test the offset map). All values are safe/reserved test values, not real data.
- **Versioning and checking (C-DE-07):** any change in the patterns bumps `version`. CI (Backend 2) compares .NET and Python on `cases.json` literally. The `pii-cases --json` command on our side prints the Python results, with no network and no keys. Backend loads the file at startup, logs `patternsVersion`, and refuses to start in production if it is missing.

Update 2026-12-19 (Master Spec v1.2.2 §3.9, verified 2026-12-19): four decisions agreed with DE refine the bullets above and remain `B1_PROPOSED_PENDING_TEAM_REVIEW` pending X-12 — **BD-90** overlap policy (collect all matches on the normalized text; sort by start ascending, then length descending, then pattern-file order; merge intersecting spans transitively, adjacent non-overlapping spans stay separate; the merged span takes the placeholder of the first match in that order — C-DE-04; span bounds on the original text, with diacritics/tatweel inside the span removed with it — C-DE-03/06); **BD-91** the `pii-cases --json` reference contract (Python 3.11+ standard library only, no network/keys; stdout JSON `{patternsVersion,total,passed,failed,results:[{id,actual,pass}]}` in `cases.json` order; stderr diagnostics without input/output text; exit codes 0/1/2 — C-DE-07); **BD-92** `digits_to_ascii` scope (ASCII/Arabic-Indic/Persian only, Devanagari a known-gap false-negative case — C-DE-03/06); **BD-93** zero-length matches fail closed (a pattern matching an empty string fails loading with a message carrying only its `id`, and a runtime zero-length match raises `ScrubFailedException` — C-DE-01/05/07). Traceability in §18.5; tasks DE-T-050 and DE-T-110.

Implementation note 2026-12-20 (DE-T-050, branch `feature/de-t-050-pii-patterns`): the DE-owned artifacts now exist locally and are recorded here as implemented paths, not as an approval of the layout. **Artifacts:** `data-engineering/contracts/pii/patterns.json` (`version` `1.0.0`, 13 patterns, no `flags` field, all eight placeholders used), `data-engineering/contracts/pii/cases.json` (40 cases), `data-engineering/contracts/pii/HANDOFF.md` (Backend 1/2 + DS handoff), and the reference implementation at `data-engineering/pii/` (`normalize.py`, `dialect.py`, `loader.py`, `engine.py`, `cli.py`, plus `__init__.py`/`__main__.py`) with the launcher `data-engineering/pii-cases` and tests in `data-engineering/tests/`. The current local DE working path is `data-engineering/contracts/pii/`; the previously proposed architectural path was `data-platform/contracts/pii/`; the final shared repository layout remains provisional until TD-AI-02 (this relocation does not approve or close TD-AI-02); no Docker volume or mount is invented. **CLI behaviour (BD-91):** `python data-engineering/pii-cases --json [--patterns PATH] [--cases PATH]` from the repository root; `--json` is mandatory; stdout is exactly one JSON object `{patternsVersion,total,passed,failed,results:[{id,actual,pass}]}` in `cases.json` order and is printed in full also on exit 1; stderr carries diagnostics without input/output text and is empty on success and on failed cases; exit 0 = all passed, 1 = a case failed, 2 = usage/file/JSON/schema error with **stdout empty**. **Open question Q1:** the Spec defines no default paths, so this reference resolves them to `data-engineering/contracts/pii/{patterns,cases}.json` relative to the current working directory — pending Backend 1/2 confirmation. **Open question Q2/Q3:** `patternIds` is treated as traceability metadata only (`pass` = literal `actual == expected` per BD-91), and the loader is strict (unknown/empty keys, empty arrays, duplicate ids, dangling `patternIds` rejected) — both pending Backend 1 confirmation for the .NET side. **Verified limitations (implemented, not bugs):** Devanagari digits are not converted (BD-92 known gap); non-ASCII email local parts and parenthesised phone formats are not detected; `id_labeled` values are digits-only (an alphanumeric value would make bare `id` swallow ordinary English words); unlabeled ID/account/card/token/password/session/address is not detected — only email and phone numbers are label-free; address spans are bounded by `[^\n]{5,70}` because `$` is forbidden, so address redaction is deliberately over-broad; rare English substrings such as `accountability` can be over-redacted (the safe direction). No Luhn/IBAN/national-ID format validation exists because the authoritative sources define none. **Portability note:** label separators are explicit classes (`[ \t\u00a0]`, `[ \t\u00a0_]`) instead of `\s`, because Python and .NET disagree on Unicode whitespace — do not "simplify" back to `\s` when porting. **Evidence:** `python -m unittest discover -s data-engineering/tests` → 186 tests OK (0 skipped, Python 3.11.9); `python data-engineering/pii-cases --json` → exit 0, 40/40 passed, empty stderr; `compileall` exit 0. This is Python-only evidence: it does not prove .NET parity (Backend 2) or AI-side enforcement (DS); both remain DE-T-110. **Delivery (2026-12-20):** PR #87 merged into `main` (merge commit `23167d091af76e6014a42be735d8586ccb188e61`; final branch HEAD `67c4e27257e00adb31794f7eb159a9322111f40d`; 17 files added, 0 deletions). The 10 meaningful commits were preserved through a Gitleaks correction: CI `secret-scan` flagged a synthetic fixture value as a generic-api-key false positive (not a real credential); the fixture was corrected and the branch history rewritten before merge, with the pre-rewrite history retained only in the local backup branch `backup/de-t-050-before-gitleaks-fix` (not pushed). Both final checks passed (`secret-scan`, `backend-build-test`). Owner-reported handoff message sent 2026-12-20 to Backend 1, Backend 2, and DS via the team group; recipient acknowledgements and technical reviews remain pending.

Implementation note 2026-12-21 (DE-T-050 follow-up, approved by DE and Backend): bounded quantifiers now follow **UTF-16 code-unit semantics** (.NET strings) through `normalize.to_utf16_view()`; `address_labeled` runs to the end of the line (`[^\n]*`); and a **Partial Redaction Guard** on BD-90 merged spans fails closed when one of the seven labeled patterns (`token`, `password`, `session`, `secret`, `id`, `account`, `card`) is followed by a non-delimiter character. Full rule, delimiters and the .NET parity scenarios are in `contracts/pii/HANDOFF.md` §4, §5.1. Evidence (Python 3.11.9): 215 tests OK, 51/51 PII cases, compileall exit 0. `patternsVersion` stays `1.0.0` — the card's bump rule conflicts with Backend tests pinning `1.0.0` (HANDOFF Q4, owner decision pending). Correction 2026-12-21: the guard now keeps the full set of guarded contributors per merged span (`Span.guard_ids`); the earlier single-id rule let an extending exempt match hide a real continuation (`"token " + "a"*128 + "@x.com" + "_SECRET9"`), which now fails closed. Evidence: 222 tests OK, 51/51 PII cases, compileall exit 0.

Final v1.1.0 update 2026-12-21 (owner-approved): `patternsVersion` is now `1.1.0` (Q4 resolved; Backend must update its pinned `"1.0.0"` assertions), `id_labeled` also accepts the Arabic labels `الرقم القومي` and `رقم قومي`, and `cases.json` grows to 56 shared success cases (no schema change; it has no version field by contract). Evidence: 229 tests OK, 56/56 PII cases at `patternsVersion=1.1.0`, compileall exit 0, all on Python 3.11.9. Unlabeled National ID (DS15) remains a documented known gap.

## 9. Qdrant and Embeddings

### 9.1 payload

| Field | Rule from Decision 29 |
|---|---|
| sourceType | ThreatFeed / FactCheck / KnowledgeBase / UserReports / ModelAnalysis |
| title | Required; UserReports is a fixed generic sentence that does not quote the report |
| url | Nullable; null for ModelAnalysis and UserReports; ThreatFeed is a public source page, not a harmful link |
| text, category, sourceName, license, datasetVersion, ingestedAt | The remaining required fields with source evidence and the dataset version |

The number of fields is nine. The JSON types/limits/date encoding/nullable category in the payload are not fully specified; DE documents the local validator with the owner and does not invent a shared contract. The public category enum has three values; Unsure is not added as an approved category or riskLabel. Verification does not mean fetching the url. The Test Set prohibition is an independent gate before the payload, not a new sourceType for the test. The Point ID for points other than reports is unspecified in the original: a local deterministic/idempotent design is recorded for review before operation, and the report UUID namespace is not generalized to other sources without evidence.

B1 proposal (C-DE-14; `B1_PROPOSED_PENDING_TEAM_REVIEW`): DE owns `payload-schema.json` with explicit types: all fields are strings, `url` = `string | null`, `category` is an enum, and `ingestedAt` = ISO 8601 UTC. `evidenceId` = the point ID (a UUID string), internal to `rasid-ai` (the list of allowed citations) and it does not appear in `sources[]`. Proposed for points other than reports: `UUIDv5(RasidKbNamespace, sourceId + ":" + recordId)`. Data Science has approved C-DE-14 as a shared contract, and the frozen `RasidKbNamespace` value is specified in the current-state clarification below. See §18.4 for the note of C-DE-43: the `title` is a fixed payload field in the source language, and no language fields are added.

**Current-state clarification 2026-12-29 (Qdrant identity and validation layering; the historical paragraphs above are preserved):** The frozen UUIDv5 namespaces are `RasidReportNamespace` = `16dee9a1-5b6c-4112-a05f-6f323ff0441a` for reports (`UUIDv5(RasidReportNamespace, reportId)`, canonical lowercase hyphenated `reportId` only, no normalization) and `RasidKbNamespace` = `2410ed76-05e7-4124-be8f-5faabf946553` for non-report points (`UUIDv5(RasidKbNamespace, sourceId + ":" + recordId)`, name string encoded as exact UTF-8 without BOM, no trimming or case normalization, and `sourceId` must not contain `:`); both values and their deterministic test vectors are frozen in `data-engineering/contracts/qdrant/identity-contract.json`. C-DE-14 is approved by Data Science as a shared contract; the Data Science Independent Artifact Review of the published artifacts remains pending and X-12 remains open. Validation is layered: (1) the published JSON Schema (Draft 2020-12) performs structural validation only — required fields, closed enums, field types, lengths and patterns, the URL restrictions expressed in the schema, non-empty/non-whitespace `title`, and patterns that reject trailing newlines in `datasetVersion`/`ingestedAt`; (2) the DE Python validator enforces every schema rule plus the semantic checks the schema cannot express — calendar validity of `ingestedAt`, and defensive URL validation such as scheme/userinfo rules, hostname and port rules, rejection of private/reserved IP addresses, and rejection of all Unicode whitespace (including U+00A0 and U+2028); (3) the DS `RetrievalPayloadContract` consumes the published schema directly, so its correctness does not depend on running the DE Python validator. Consequently, schema acceptance of a calendrically invalid date such as month 13 does **not** mean the date is valid; that check is currently the DE Python validator's responsibility. The schema alone does not verify DNS resolution or URL reachability, and not every Python-validator rule is expressed in the schema.

### 9.2 config and the Initial Candidate

The config is read-only: modelId, modelSlug in lowercase letters, digits, and hyphens, a pinned version, vectorSize. The collection is `claims_v1_<modelSlug>` and the alias is `claims_current`. DE owns config/collections/alias, rasid-pipelines is the only writer, and rasid-ai is the only reader/searcher; it verifies dimensions at startup, rejects a mismatch, and shows activeModel in health. .NET and the clients do not connect to Qdrant.

Decision 43 allows starting `BAAI/bge-m3` locally, dense/cosine/1024, modelSlug=bge-m3 and claims_v1_bge-m3. The MIT licence is mentioned as candidate information that **must be verified**, as well as the commit, before the build. DE-T-063 verifies and prepares the config and an initial resource measurement without waiting for the final selection or test_open; it does not change an operational alias in this task. TD-AI-02 governs the shared mount/layout, not the candidate study.

If `multilingual-e5-small` is chosen (BD-06), `embeddings.json` must include `queryPrefix` and `passagePrefix` — BD-06 requires them because E5 needs them, and the field names are a DS/DE decision — and a written agreement that they are part of the shared contract is required before relying on them (C-DE-13). The current AI loader (`ai/rasid_ai/embeddings_config.py`, observed 2026-12-17) reads only `modelSlug` and `vectorSize`, so the configuration contract and the loader integration gap remain `OPEN_QUESTION`; DE does not implement or modify the AI loader. Re-verified 2026-12-20 against `origin/main` `a14443a` (DS fix `737303b`): the loader now requires all four shared fields (`modelId`, `version`, `modelSlug`, `vectorSize`), closing the two-field gap; `queryPrefix`/`passagePrefix` (BD-06) are still not read and the written shared-contract agreement of C-DE-13 is still absent, so the `OPEN_QUESTION` now concerns the prefixes and that agreement. Model weights are loaded offline from the read-only `rasid-models` volume (`HF_HOME=/models`, `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`) and are not merged into the image; DE only verifies the licence and the commit (DE-T-063) (C-DE-12; B1: BD-88, REQ-DE-23).

**Current-state clarification 2026-12-26 (partial TD-AI-02 approval for the embedding configuration/mount contract only; historical paragraphs above are preserved unchanged):** The shared configuration file is `config/embeddings.json` at the repository root, containing exactly `modelId`, `version`, `modelSlug`, and `vectorSize` (the BGE-M3 configuration contains no licence or prefix fields; the licence remains in the DS model manifest, and the separate BD-06/E5 queryPrefix/passagePrefix question under C-DE-13 remains OPEN). DE owns creation and maintenance of this shared configuration. Agreed ownership: DE owns the shared configuration, Qdrant collections, and aliases; DS owns model assets, `ai/scripts/fetch_models`, OCR configuration, and model manifests; Backend 2 owns root Compose, environment variables, volume mounts, and G9 implementation/verification. Partially approved mount contract: `config/embeddings.json` is mounted read-only at `/config/embeddings.json`; model manifests are mounted read-only at `/manifests`; `rasid-models-init` is the only writer to the `rasid-models` volume; `rasid-ai` and `rasid-pipelines` consume the model volume read-only; the model cache is dedicated to the initializer; startup ordering uses `service_completed_successfully`, including `rasid-kb-init`, according to BD-87. **Limitations preserved explicitly:** TD-AI-02 is only partially approved and remains `OPEN`; G9 Compose/VPS implementation and production verification have **not** been completed by this documentation change; no production readiness or final model promotion is claimed; cross-encoder output parity remains deferred until the DE encoder exists; runtime initialization, startup, and healthcheck evidence must not be described as completed unless independently verified.

### 9.3 Collection, Evaluation, and Promotion Cycle

1. DE-T-062 prepares an empty candidate collection and verifies dimension/schema and permissions after the service/config is available; it does not enter test data and does not approve the final model. Closing it does not require an alias or a live DS read; the live verification moves to DE-T-080 after the KB is filled.
2. DE-T-080 builds only the permitted KB after DE-T-042 and fills the candidate; it performs candidate validation and then the conditional local alias/read/health integration below. No production promotion; therefore no hidden cycle between preparing the collection and filling it.
3. DS starts locally in parallel with the evaluation per 35/43. If it needs claims_current in a local environment, DE establishes the local alias after the validity of the collection/data and the required initial measurement, and records that it is a non-production candidate. A shared/production environment alias is not redirected within the setup. The mechanism of separating a local environment and its paths is within TD-AI-02; no alternative alias is invented.
4. DE-T-061 compares bge-m3 with multilingual-e5-large and Qwen3-Embedding-0.6B, and multilingual-e5-small is possible when memory is tight. It starts with about 100 real claim/fact-check pairs and a realistic Egyptian human sample per the approvals; it expands to about 200 if the difference between the best is less than about 10 points; a tie within the noise is settled by licence, size, and operational simplicity. DS measures retrieval and DE decides; the candidate preparation is not tied to the final evaluation.
5. DE-T-064 is for the final promotion: retrieval/CPU/RAM/license evidence and the commit, TD-AI-01 capacity, a new collection and re-ingestion from test-free versions and verification, then DE switches claims_current. A failure of any gate keeps the previous alias; no claim of partial success. The absence of the Egyptian sample is declared and data is not generated to justify the approval.
6. `rasid-kb-init` (exception, create-only): a DE decision as the owner of the alias per Decision 33, `B1_PROPOSED_PENDING_TEAM_REVIEW`, open to objection through A/12 (see §18.4). It runs as a one-shot on the `ai` profile in any environment that has it (including the VPS), and creates the collection `claims_v1_<modelSlug>` (per `embeddings.json`) and the `claims_current` alias only when absent, on an empty candidate collection free of test data and labeled "non-production candidate"; it is idempotent and NEVER moves an existing alias; `rasid-ai` waits for it (`service_completed_successfully`). It is an exception to items 3 and 5 only for creation when absent; every production promotion/move of the alias remains DE-T-064, a DE decision after the evaluation (C-DE-11; B1: BD-87, REQ-DE-22/27).

E5 query/passage prefixes are required by BD-06 if e5-small is selected, but they do not add shared config fields before agreement: the AI loader read only `modelSlug` and `vectorSize` (observed 2026-12-17; re-verified 2026-12-20 — it now requires all four shared fields `modelId`/`version`/`modelSlug`/`vectorSize` but still not `queryPrefix`/`passagePrefix`), so the configuration contract and the loader integration gap remain `OPEN_QUESTION` and neither is finalized here. The collection naming when switching the commit with the same modelSlug is not settled by the rule `claims_v1_<modelSlug>`; OPEN_QUESTION for DE and DS/Backend 2 through change management before this type of switch, with no invented suffix and no overwrite of the active collection.

## 10. Python, Prefect, Storage, and Operations

A Prefect 3.x wrapper for Python functions with explicit inputs and outputs and an independent CLI; the minor version/dependencies are verified from the official source and pinned during implementation, not in this document. PostgreSQL 16 is for metadata only; pg_trgm is created by an init script and Backend 2 verifies its presence in CI. DE owns the Dockerfiles/config for rasid-pipelines and rasid-pipelines-db and the Qdrant setup; Backend 2 owns the root Compose and .env.example, CI, secrets, and internal sharing. No new service, DB, or broker, and no Kafka/Spark/Airflow/dbt.

The functions: source gate, transforms, manifest/hash, isolated test lifecycle, leakage check, payload/KB build, baseline/prompt data handoff, gated reports, UTC aggregation. The scheduler/deployment/interval/retry/batch/concurrency/watermark name is not approved; no operational default is set. The accepted API does not specify pagination/cursor, so no incremental watermark is invented. A source-specific update strategy, record identity, and schema evolution are proposed locally after inspecting the source and reviewed before the build; changing a shared contract goes through A/12. The B1 initial values (the 15-minute schedule, the last-two-days window, GET `limit` 100/500) are recorded in §4.4, §11.2, and §12 as initial values pending team review, not as approved defaults; the retry numbers and the per-cycle iteration cap are initial configuration values (B1 gave none) (logged in §18.4).

The transforms are deterministic; run timestamps such as ingestedAt are not a promise that bytes are identical across different run times. A documented version is rebuilt from pinned inputs/config/pattern/model versions, and the integrity of the output manifest is verified. Logs record counts/status/version/a safe reason without content or secrets; the exact event schema and alert routing is a local proposal, not a new SLA.

The architectural storage is name/version outside Git and a backup; manifests/hashes are in Git. `$RASID_DATA_DIR/<name>/<version>/`, the values ./data and /srv/rasid-data, config/embeddings.json, and data-platform/ are all TD-AI-02 proposals. The Test Set read-only property is approved in 34; the `:ro` mount mechanism is tied to the layout. Named volumes for SQL/Qdrant/PG, Windows/WSL2, and LF/profiles are proposals the team has not approved; do not assume chmod on NTFS. The proposed operating interface is docker compose/Python CLI, with no bash/Make requirement on Windows. A second encrypted copy outside the primary machine for every data release per B/DE; the restic tool is proposed and needs verification; DE does not perform root integration.

Temporary interim storage/quarantine, if the local design needs it, is limited to what the licence/consent and the agreed retention allow; no store of raw reports, mapping, or extra content copies for diagnosis. A failure saves safe evidence and prevents publication. No alias switch or outcome Ingested after a source/scrub/leakage/payload/vector failure. Re-sending a report after a successful upsert is governed by H-04 alone.

B1 values for operations (status `B1_PROPOSED_PENDING_TEAM_REVIEW`; the root Compose is Backend 2's):

- **Deliverables (C-DE-36):** the Dockerfiles/config of `rasid-pipelines`; `rasid-pipelines-db` (`postgres:16` + an init for `pg_trgm`); the Qdrant setup with a pinned version + a healthcheck; and `rasid-kb-init`. Non-root where possible (`user: postgres` with the volume permissions, mindful of WSL2). The `pg_trgm` script runs on an empty data dir only. Backend 2 adds them to the root Compose (B1: REQ-DE-22).
- **Profiles (C-DE-37):** `core` (db, api) · `ai` (ai, qdrant, kb-init, models-init) · `pipelines` (pipelines, pipelines-db). `pipelines` needs `ai` with it (Qdrant and kb-init): `docker compose --profile ai --profile pipelines up`. The root Compose is Backend 2's (B1: BD-04).
- **Networks (C-DE-38):** separate networks (all `internal: true` except the egress): `net-data` (db, api, pipelines) · `net-ai` (api, ai) · `net-kb` (ai, qdrant, pipelines, kb-init) · `net-pipe-db` (pipelines, pipelines-db) · `net-egress` (ai, api for FCM, and the published port). **`rasid-pipelines` reaches only `rasid-api:8080`, `rasid-db:1433`, `rasid-qdrant`, and `rasid-pipelines-db`, with no general egress.** **Downloading sources is a separate CLI step outside the persistent container.** Control of private addresses with `DOCKER-USER` on the VPS is Backend 2's (B1: BD-86, REQ-DE-25).
- **Environment names (C-DE-39):** `RASID_API_BASE_URL=http://rasid-api:8080` · `RASID_INTERNAL_SERVICE_KEY` · `RASID_PIPELINES_SQL_CONNECTION` · `RASID_QDRANT_URL=http://rasid-qdrant:6333` · `RASID_DATA_DIR=/data` (a path inside the container only; the host binding remains TD-AI-02) · `PREFECT_API_DATABASE_CONNECTION_URL` (if Prefect) · `POSTGRES_USER/PASSWORD/DB` · `HF_HOME=/models` with `HF_HUB_OFFLINE` and `TRANSFORMERS_OFFLINE` · `config/embeddings.json` read-only. Secrets come from the environment (B1: REQ-DE-23, Spec §14).
- **CLI and Prefect (C-DE-40):** AD-40 is unchanged. Execution order only: a standalone CLI first, then the Prefect wrapper. **The CLI itself produces run logs/evidence** (DE-NFR-006). The specified command names: `verify-manifests` (`--manifests-only` and `verify-data`), `pii-cases --json`, and a backfill command with `--from/--to`. Measure Prefect and PostgreSQL memory on the VPS before adoption (B1: REQ-DE-26).

## 11. Reports: The Approved Contract, the Pending Extension, and Retention

### 11.1 Decision 27 — APPROVED

Backend 1 owns Reports and its two paths, internal outside the public Swagger with a service key from the environment and the Compose network. GET /internal/reports/accepted returns only Accepted not yet ingested: `[{ reportId, cleanedText, category }]`; no UserId/ScanId/timestamps or image/snapshot. POST /internal/reports/{id}/outcome accepts Ingested or Discarded and datasetVersion **optional in the text of Decision 27**. Ingested clears UserId and ScanId and keeps the text and the category; Discarded deletes the report. The Pending/Ingested marker is internal; DE does not read Reports directly.

### 11.2 H-04 / TD-DE-01 — RECOMMENDED_PENDING_TEAM_APPROVAL

The internal table and the scenarios of the original show the H-04 extension, and do not change the status of Decision 27. No ingestion activation before Backend 1 and DE approve the published contract. H-04 proposes reportId as a stable key and UUIDv5(RasidReportNamespace, reportId), and datasetVersion required at Ingested and optional only at Discarded. The actual namespace, the GET limit/pagination, and the details of a report disappearing during processing were unspecified in the source; B1 now proposes values for them (below), recorded as `B1_PROPOSED_PENDING_TEAM_REVIEW`. They close the open questions but do not promote H-04, which remains `RECOMMENDED_PENDING_TEAM_APPROVAL`: specified by B1, activation after team approval (X-12) and publication of the contract (C-DE-25); no fields or values are invented beyond those.

A successful upsert then a failed outcome: GET returns the report, the upsert is repeated for the same point and the same version, then the outcome. A repeated Ingested with the same version returns 204 with no change; a different version is a conflict and requires a declared reprocessing. A rebuild into a new collection from approved versions after leakage/validation, then the alias per §9; a retry does not change datasetVersion. Account-deletion/report-disappearance races are not handled by storing a raw copy or bypassing Backend; the B1 proposal below handles the `404` case, and a rejection/settlement contract at the owner is still required before the path is operated (the approval is X-12).

B1 values, recorded as pending inputs (status `B1_PROPOSED_PENDING_TEAM_REVIEW`; DE-T-090 remains `BLOCKED`):

- **Connection (C-DE-16):** `http://rasid-api:8080/internal/reports/*` with the `X-Service-Key` header from `RASID_INTERNAL_SERVICE_KEY`. `401` = wrong key: stop and report, no retry (B1: REQ-DE-07).
- **`GET /internal/reports/accepted?limit=` (C-DE-17):** `limit` default 100 and maximum 500. The response is an array `[{reportId, cleanedText, category}]` only (no UserId/ScanId/timestamps), for `Accepted` reports whose `IngestionState=Pending` only, in FIFO order (internal acceptance date, then `Id`). The `X-Pending-Count` header carries the remaining count. Repeat the call until empty under a per-cycle iteration cap (B1 gave no specific number; it is set in the configuration). The schedule is initially every 15 minutes (an initial B1 value) (B1: BD-60, REQ-DE-08).
- **Processing (C-DE-18):** second scrub + quality + the mandatory Test Set leakage check, then `upsert` with `UUIDv5(RasidReportNamespace, reportId)`. The value of the namespace is fixed by DE as a constant at implementation and documented here as `RasidReportNamespace` = `16dee9a1-5b6c-4112-a05f-6f323ff0441a`, and changing it later duplicates the points (B1: REQ-DE-09).
- **`datasetVersion` on retry (C-DE-19):** the `datasetVersion` required in `Ingested` does not change with a retry. The resolution: on a retry read `payload.datasetVersion` from the existing point in Qdrant and reuse it (there is no DB for our state; PostgreSQL is for Prefect only).
- **`POST /internal/reports/{id}/outcome` (C-DE-20)** (B1: Master Spec §8.3, REQ-DE-10):

| Case | Backend response | DE action |
|---|---|---|
| `Ingested` with a required valid `datasetVersion` (`[A-Za-z0-9._-]{1,64}`) | `204` | Commit after the `204` |
| `Ingested` again with the same `datasetVersion` | `204`, no change | Treat as success |
| `Ingested` with a different `datasetVersion` | `409` | Stop and report |
| `Ingested` with an invalid `datasetVersion` | `400` | Stop and report |
| `Discarded` (`datasetVersion` optional) | `204`, and also `204` for a deleted report | None |
| `Ingested` and the report not found | `404` | Delete the Qdrant point (`UUIDv5(...)`) and the staging copy in the same event, and log without text |
| Any call with a wrong key | `401` | Stop and report, no retry |

- **Rejection and failure (C-DE-21):** a permanent rejection (scrub/leakage/quality) = `Discarded`. A transient failure (for example Qdrant down) = no outcome, and the report stays for the next cycle. Never modify Reports directly.
- **Account-deletion race (C-DE-22):** if `Ingested` returns `404`, delete the Qdrant point and the dataset staging copy in the same event, and log without text. Write order: staging before outcome, commit after `204`, delete both on `404` (B1: REQ-DE-11). The staging copy is a versioned copy of the report text used to rebuild the collection (because `GET accepted` does not return an ingested report again). User consent must cover the report entering a dataset (X-05, owned by UX).
- **Retry (C-DE-23):** if `upsert` succeeded and `outcome` failed, repeat the `upsert` with the same point ID and then the `outcome`, with doubling backoff and a maximum. The numbers are initial values in the configuration (B1 gave no numbers).
- **Logging (C-DE-24):** `reportId` and the result only; no `cleanedText` or excerpt.
- **Status (C-DE-25):** H-04 remains `RECOMMENDED_PENDING_TEAM_APPROVAL`. B1's numbers closed the namespace, the GET limit/pagination, the deletion race, and the 400/404/409 behavior, but activation is after team approval (X-12) and publication of the contract.

### 11.3 Source, Consent, and Retention — Decisions 17, 19, 20, 24, 25, 28

consentGiven covers the review and the use of the cleaned text in knowledge, evaluation, and baselines/prompts. With scanId, Backend extracts the saved text and does not allow modifying it; without it, the direct text is cleaned, and the raw report is not saved. DE receives only after the first scrub, and applies the second scrub, quality, and leakage before insertion. No original image in a report.

| State/event | Approved Backend 1 behavior | What DE commits to |
|---|---|---|
| PendingReview | A cleaned copy and an independent snapshot; deleting a Scan does not delete the report copy | No ingest and no raw/snapshot access |
| Accepted not Ingested | Deletes the snapshot after the decision; keeps cleanedText/category until ingestion | No insertion except through the internal API after the gates |
| Rejected after the decision | status only; deleting text/category/snapshot per the status description | Not a data source and no ingestion |
| Account data deletion | Deletes PendingReview, Rejected, and every Accepted not ingested | Do not assume continued eligibility of a copy received before the deletion; the race contract is proposed by B1 (a `404` on `Ingested` deletes the Qdrant point and the staging copy) and is pending team approval |
| Accepted and Ingested | cleanedText/category remain after scrub, review, and unlinking UserId/ScanId; its anonymous contribution is not deleted | An anonymous copy not linked to the user; respect isolation and consent |
| Discarded outcome | Deletes the report | No direct SQL and no raw diagnostic retention |
| Scan Failed/Cancelled or DELETE Scan | Deletes the content immediately; an independent PendingReview is not affected by deleting the Scan alone | Not an alternative source store for DE |

TD-X-02 does not permit an automatic TTL for Completed; the current manual retention policy remains until an approved change. The wording of deleting Rejected in Decision 24 is kept alongside Decision 25's status-only after rejection; the supported interpretation: no rejected content, and the remaining status is deleted at account deletion. Any different interpretation is settled by Backend 1, not DE.

The staging copy of ingested reports (C-DE-22) is DE's own operational copy, used only to rebuild the collection. No retention period or TTL is defined for it, and none is invented here; user consent must cover the report entering a dataset (X-05, owned by UX).

## 12. Trends and k Privacy

Decisions 23/30: Backend 1 creates the tables/migrations, Backend 2 creates facts for every Completed, and DE reads ScanTrendFacts only and owns SELECT/INSERT/UPDATE/DELETE on TrendDailyCategoryCounts and TrendDailyDomainCounts only, over the internal network after the migrations. No facts writes and no access to Reports/ScanJobs/TrendIngestionLedger/any other table. The permissions are verified from grant evidence or fixtures owned by Backend, without extracting forbidden content under the pretext of testing.

The described facts: day is a UTC date, category, verdict, domain nullable; without userId/scanId/text. Backend determines the registrable domain per the Public Suffix List in lowercase: the entered link for inputType=Link; otherwise the first extracted.links in its order; otherwise null. Backend does not exclude shorteners and DE does not re-extract the domain from a raw URL.

Category counts are for every Completed; domain counts are only Suspicious/Dangerous; a null domain is ignored. shorteners are excluded **in domain aggregation only** with a DE versioned list. A UTC day is rebuilt with DELETE + INSERT for both targets in one transaction; a failure rolls back. The API sums the inclusive UTC period; Backend 2 suppresses topDomains whose period total is below k, not DE and not a daily deletion of small rows. Account deletion does not restore old days and does not remove the anonymous contribution.

**H-07/TD-DS-01 pending:** The original shows category=null only with Unsure, one null row in TrendDailyCategoryCounts, and unclassifiedCount separate from byCategory. This semantics is kept as a recommended design; the exact nullable key/schema and the implementation of the API version are owned by Backend 1/2 after approval. After approval: sum(byCategory.count)+unclassifiedCount=sum(byDay.count) for every period; no new enum and no status condition in the facts SELECT because facts are Completed already, and DE does not invent a status column. The remaining authorized aggregation can have its functions prepared without H-07, but running the affected schema/production waits for the contract.

H-03/TD-BE-02 concerns exactly-once fact creation at Backend, and blocks production trends together with H-07 and the k decision as the register decides; DE does not reach the Ledger or HMAC keys. TD-X-01: the placement of the exclusion is settled in C77 and is not a new design gate; an operational confirmation is required to prevent merging a conflicting behavior.

**shorteners list:** data-platform/contracts/trends/shorteners.txt is a proposed path awaiting TD-AI-02. SpamAssassin active-services is a proposed source whose licence/version/coverage is verified. The proposed initial list: bit.ly, bitly.com, tinyurl.com, is.gd, ow.ly, buff.ly, rebrandly.com, cutt.ly, shorturl.at, t.ly, bl.ink, bit.do, clck.ru. The amzn.to exception in v1 is described by a DE section; it is reviewed with data, and the candidate list is not automatically turned into a verified registry.

**k:** TD-DE-03 recommends 5 and minimum 3, which are not approved values. DE-T-101 measures the hidden-row ratio from real data for the options, and documents the period, the denominator, and the count; the definition of the denominator/measurement level is reviewed with Backend 2 and is not invented as a contract. The measurement does not wait for the approval of k; the production fixation waits for the decision of Backend 2 and DE, and Frontend displays the output from the API.

B1 values for trends (status `B1_PROPOSED_PENDING_TEAM_REVIEW`):

- **Connection and permissions (C-DE-26):** `RASID_PIPELINES_SQL_CONNECTION` with the login `rasid_pipelines`: `SELECT` on `ScanTrendFacts`, `SELECT/INSERT/UPDATE/DELETE` on `TrendDailyCategoryCounts` and `TrendDailyDomainCounts`, and `DENY` otherwise. Any DDL or new index is a request to Backend 1. Acceptance test: the login fails on `SELECT` from `Reports` and on `INSERT` into `ScanTrendFacts` (B1: BD-57, REQ-DE-14).
- **Facts DDL (C-DE-27):** `ScanTrendFacts(Id bigint IDENTITY, Day date, Category nvarchar(20) NULL, Verdict nvarchar(20) NOT NULL, Domain varchar(253) NULL)`. The domain is **punycode ASCII lowercase**. `Day` = the UTC date of `CompletedAt`. No userId/scanId. Read-only for us (B1: Spec §5.4).
- **Aggregates DDL (C-DE-28):** `TrendDailyCategoryCounts(Id identity, Day, Category nvarchar(20) NULL, Count int >= 0)` with `CHECK (Category IS NULL OR Category IN ('Scam','Misinformation','Normal'))` and a unique index `(Day, Category)` (it allows one `NULL` row per day). `TrendDailyDomainCounts(Id identity, Day, Domain varchar(253), Count int > 0)` with a unique index `(Day, Domain)`. **The `Category = NULL` row and the affected production run stay behind H-07** (still pending) (B1: BD-56).
- **Aggregation rules (C-DE-29):** categories: all rows `GROUP BY Day, Category` **with a `NULL` row** for the unclassified. Domains: `Verdict IN ('Suspicious','Dangerous')`, `Domain IS NOT NULL`, and `Domain` is not in the shorteners list (the comparison after `lower()`).
- **Transaction (C-DE-30):** **one transaction per day covers both tables** (`DELETE` for both, then `INSERT` for both, and a failure = rollback for both) (Decision 30). The DB is on `READ_COMMITTED_SNAPSHOT` (from Backend, `db/init/00-rcsi.sql`), so the reader is not blocked (B1: BD-58/59, REQ-DE-17).
- **Schedule and backfill (C-DE-31):** rebuild the **last two UTC days every 15 minutes** (an initial B1 value). Do not start before `rasid-api` is healthy (migrations). A one-time **backfill `--from/--to`** command for any older days. **No deletion of older days** (B1: REQ-DE-18). These are initial values from B1, not defaults approved by DE, and they are measured.
- **shorteners (C-DE-32):** the list carries a version `shorteners.vN` owned by DE. Record the version in **every run**, and **any change of the version triggers a backfill of the whole window**. The exclusion happens at aggregation time only (B1: REQ-DE-19).
- **k measurement (C-DE-33):** a report of the ratio of hidden domains at k=3, k=5, and k=10 over periods of **7, 30, and 90 days** (default 30), on real data only. The API (Backend 2) suppresses on the **period total**. Backend initially sets `RASID_TRENDS_MIN_K=5` and refuses to run below 3 (B1: REQ-DE-20, BD-55). TD-DE-03 remains `RECOMMENDED_PENDING_TEAM_APPROVAL`.
- **Reconciliation (C-DE-34):** `Σ byCategory + unclassified = Σ byDay`. Backend computes all of them from the categories table, so reconciliation is guaranteed by construction there. **Our reconciliation is against `ScanTrendFacts` directly** (`COUNT` per day), so that any distortion on our side shows (B1: REQ-DE-21).
- **Not DE's (C-DE-35):** there is no `userId`/`scanId`. Backend is the one that extracts the registrable domain (PSL) and owns the Ledger/HMAC (H-03). DE does not re-extract the domain and does not touch the Ledger.

## 13. Security, Privacy, and External Integrations

H-01 is mandatory: DS/rasid-ai enforces an in-memory, fail-closed scrub before an LLM/external embeddings; DE provides patterns/input cases and data-quality review only, Backend 1 scrubs reports, Backend 2 owns CI/network/secrets. No secrets or raw/pre-scrub or redacted text or mapping in logs/errors/cache keys; any mapping is inside the AI request memory only and is destroyed and does not reach DE. The patterns do not prove complete PII removal; FP/FN review and disclosure are at the owners.

H-05 is mandatory and owned by DS/rasid-ai with Backend 2 outbound controls: http/https only; prevent credentials/non-permitted ports; check all A/AAAA and prevent every non-public/metadata/Compose address; the same resolver/IP approved for the connection and a peer check with the original Host/TLS SNI; manual redirects with re-verification; disable environment proxies; time/size/content-type limits. The original mentions a limit of three redirects and describes operational values that need a benchmark; DE does not fix defaults or implement a fetcher, but requests the owner's evidence. DE does not fetch the user's link on behalf of the service; source acquisition of licensed public sources is not an authorization to fetch arbitrary user URLs.

| Integration | Ownership and sharing limit | Activation gate |
|---|---|---|
| LLM | rasid-ai only; minimally redacted text/claims/evidence without account/identity/mapping or a full user URL by default | H-01 and TD-SP-03 review of retention/training/location and UX disclosure |
| external embeddings | A redacted query/chunk only; DE provides the artifact/config and does not open an external transfer within the local candidate | H-01 and provider review and disclosure; a model change goes through §9 |
| Local OCR | DS inside rasid-ai; the image is not saved after analysis and does not reach reports/DE | Decision 1 and H-06 for production image values |
| External OCR | Not the baseline; no automatic activation or fallback on local failure | TD-DS-03: a separate exception, explicit consent, image transfer, provider/retention policy, and a privacy and metadata-threat review; textual redaction does not protect an image before OCR |
| Threat Feeds | DS; a registrable domain or a normalized URL without userinfo/query/fragment, or a smaller indicator | Provider terms and privacy; the display is a public source page only |
| Fact Check | DS; a redacted claim and the least sufficient context, not the whole message if the claim suffices | Retention and privacy terms before activation |

DE requests integration evidence and does not implement the choice of an LLM or OCR provider, SSRF, or UI. The H-06 image limits/TTL numbers are `PROPOSED_PENDING_APPROVAL`; H-08 Admin inheritance is `OPEN_QUESTION`, with no DE change. TD-RF-01, disclosure of the retention of anonymous aggregates, is a privacy-review gate before release, and it does not block developing the aggregator. No retention change outside design §11.

Note on Threat Feeds (X-02, `OPEN_QUESTION`): this is open and is not a task on DE now. The inclination of DS/DE/B1 is toward periodically downloading the lists into a read-only file that `rasid-ai` reads locally (better privacy and latency), with a licence review and clarifying that AD-41 is for knowledge texts, not URL lists. It is an `OPEN_QUESTION` recommendation only; no implementation and no task before the team decision (C-DE-41).

## 14. Test and Verification Structure

DE tests: deterministic transforms; source acceptance/rejection of the unknown; manifest modification; real exact/n-gram/embedding calibration; leakage before any KB/baseline/prompt/report build; payload/types/URL/title; candidate config/dimensions; CLI/Prefect; transactional aggregation/reconciliation; rebuild after failure. Software fixtures are safe and are not counted as datasets or real calibration pairs.

The required external owner tests: Backend 2 regex parity/hash CI and network/Compose, Backend 1 SQL migrations/permissions/Reports retention, DS H-01/H-05/startup/health/retrieval, Backend 2 period k filtering. DE-T-110 gathers the evidence and tests the limits of its contract; it does not read the forbidden tables and does not modify the owner's application. The H-04 and nullable H-07 tests are executed only after approval. A skipped/blocked suite is not passed as PASS.

Tests added by the B1 values (status `B1_PROPOSED_PENDING_TEAM_REVIEW`):

- Regex constraints and ReDoS: a test for the forbidden features and ReDoS tests for every pattern; `cases.json` runs on Python and is compared literally with .NET in Backend 2's CI, including diacritics/tatweel inside numbers (the offset map) (C-DE-03/05/06/07).
- `rasid-kb-init` idempotency: restarting it does not move an existing alias, and it creates only on an empty candidate collection (C-DE-11).
- The two modes of `verify-manifests`: `--manifests-only` without network or data and with a non-zero exit code on failure, and `verify-data` with its digest pinned in Git (C-DE-08/09).
- Backfill: `--from/--to`, and a full-window backfill after a `shorteners.vN` change (C-DE-31/32).
- Report race (after H-04 only): a `404` on `Ingested` deletes the point and the staging copy and logs without text; and reuse of `payload.datasetVersion` on retry (C-DE-19/22).
- Offline models: `rasid-ai` and `rasid-pipelines` work with `HF_HUB_OFFLINE=1` from the read-only volume (C-DE-12).
- Permissions: the login `rasid_pipelines` fails on SELECT from `Reports` and on INSERT into `ScanTrendFacts` (C-DE-26).

The negative tests: unknown source/license, scrub failure, manifest drift, Test Set exact/near overlap, vector mismatch, Qdrant/PG outage, SQL rollback, report upsert-success/outcome-failure after H-04. The expected result is preventing the affected publish/alias and recording a safe failure. A DONE status needs an inspectable command/result/artifact/version/date; there is no application or tests in the current inventory, and no invented numeric performance criterion.

## 15. Integration matrix

| Producer | Consumer | contract/data | decision status | failure/handoff evidence |
|---|---|---|---|---|
| DE | Data Scientist | datasets, manifests, Test Sets, config/alias | 31–35,41–43 `APPROVED` | hashes/leakage report/config validation |
| DE | Backend 1 | patterns/tests; report outcome use | 21,27,32 `APPROVED`; H-04 pending | parity/handoff record |
| Backend 1 | DE | accepted-report APIs; facts schema | 27,23 `APPROVED` | OpenAPI/internal contract, migrations evidence |
| Backend 2 | DE | Compose/CI/config mount/network | 10,26,33,40 `APPROVED`; TD-AI-02 pending layout | integration run evidence |
| DE | Backend 2/React 2 | aggregates/shortener/k measurements | 23,30 `APPROVED`; k pending | reconciliation and permissions |
| Data Scientist | DE | retrieval evaluation/data defects | 8,35 `APPROVED` | evaluation artifact |
| Backend 2 | DE | The profiles (`core`/`ai`/`pipelines`), the separate networks, the wiring of `rasid-models-init`, and the `DOCKER-USER` private-address controls on the VPS | `B1_PROPOSED_PENDING_TEAM_REVIEW` (B1: BD-04, BD-86); TD-AI-02 pending layout | integration run evidence |
| Data Scientist | DE | `ai/scripts/fetch_models` (the `rasid-models` volume, offline) | `B1_PROPOSED_PENDING_TEAM_REVIEW` (B1: BD-88) | script and offline-run evidence |
| Backend 1 | DE | The DDL of `ScanTrendFacts` and the two aggregate tables, `READ_COMMITTED_SNAPSHOT`, and the internal Reports paths with the outcome table | `B1_PROPOSED_PENDING_TEAM_REVIEW` (B1: BD-56..59, Master Spec §8.3); H-04 pending | migrations and contract evidence |
| DE | Backend 2 | The CI commands `verify-manifests --manifests-only` and `pii-cases --json`, and the shared PII files | `B1_PROPOSED_PENDING_TEAM_REVIEW` (B1: REQ-DE-24, REQ-DE-01..04) | CI run evidence and parity results |

Handoff additions: H-01/H-05 evidence from DS and Backend 2 to DE-T-110; OCR exception/retention evidence from the external owners; the TD-RF-01 aggregates text from UX/UI before DE-T-120. The H-07 nullable rules do not become an implemented contract before TD-DS-01. Observed 2026-12-17: the root CI (`.github/workflows/backend-ci.yml`) does not yet implement the PII parity (`pii-cases`) or the manifest (`verify-manifests`) gates; both remain Backend 2's responsibility and are not claimed as running. Re-verified 2026-12-19: `backend-ci.yml` still runs only dotnet build/test, vulnerable-package check, and secret scan — no parity or manifest gate. Re-verified 2026-12-20 at `origin/main` `a14443a`: unchanged — still no `pii-cases` parity and no `verify-manifests` gate.

## 16. Configuration reference

| key/artifact | purpose | required/state | owner |
|---|---|---|---|
| embeddings config: `modelId`,`modelSlug`,`version`,`vectorSize` | compatible vectors/collection | required architecture; path `PROPOSED_PENDING_APPROVAL` | DE config, Backend 2 mount |
| `claims_current` | active Qdrant alias | `APPROVED` | DE |
| `RASID_DATA_DIR` | external datasets path; B1 proposes `/data` as a path inside the container only, and the host binding remains TD-AI-02 (C-DE-39) | `PROPOSED_PENDING_APPROVAL` | DE/Backend 2 |
| PostgreSQL connection | Prefect metadata | required but actual key/value `NOT_VERIFIED` | DE service config |
| `RASID_INTERNAL_SERVICE_KEY` | Backend API service auth | specified secret; environment ownership Backend 2 | Backend 2 |
| k setting | domain suppression | `RECOMMENDED_PENDING_TEAM_APPROVAL` | Backend 2 + DE |
| `RASID_API_BASE_URL=http://rasid-api:8080` | The base URL of the Backend internal API | `B1_PROPOSED_PENDING_TEAM_REVIEW` | DE service config |
| `RASID_PIPELINES_SQL_CONNECTION` | The SQL Server connection with the login `rasid_pipelines` (C-DE-26) | `B1_PROPOSED_PENDING_TEAM_REVIEW`; a secret from the environment | DE service config; the login is Backend 1's |
| `RASID_QDRANT_URL=http://rasid-qdrant:6333` | The Qdrant address | `B1_PROPOSED_PENDING_TEAM_REVIEW` | DE service config |
| `RASID_PII_PATTERNS_PATH` | Path to the DE-owned `patterns.json` (Master Spec §14) | Official evidence: Master Spec v1.2.2 §14, verified 2026-12-19; the AI settings code reads this variable today; the canonical path/mount remains TD-AI-02 `OPEN_QUESTION` | DE files; read by `rasid-ai`, loaded by the Backend at startup (Spec §11) |
| `RASID_PII_CASES_PATH` | Path to the DE-owned `cases.json` (Master Spec §14) | Official evidence: Master Spec v1.2.2 §14, verified 2026-12-19; no `RASID_PII_CASES_PATH` support exists in the AI settings code today (not claimed); the canonical path/mount remains TD-AI-02 `OPEN_QUESTION` | DE files; .NET/Python parity use per Spec §11/§15.3 |
| `PREFECT_API_DATABASE_CONNECTION_URL` (if Prefect) | The Prefect metadata DB connection | `B1_PROPOSED_PENDING_TEAM_REVIEW`; a secret from the environment | DE service config |
| `POSTGRES_USER`/`POSTGRES_PASSWORD`/`POSTGRES_DB` | The `rasid-pipelines-db` setup | `B1_PROPOSED_PENDING_TEAM_REVIEW`; secrets from the environment | DE service config |
| `HF_HOME=/models`, `HF_HUB_OFFLINE`, `TRANSFORMERS_OFFLINE` | The offline models from the read-only `rasid-models` volume (C-DE-12) | `B1_PROPOSED_PENDING_TEAM_REVIEW` | DE/DS; Compose wiring Backend 2 |
| `RASID_TRENDS_MIN_K` | Backend's k setting: initially 5, and it refuses to run below 3 (C-DE-33) | `B1_PROPOSED_PENDING_TEAM_REVIEW`; TD-DE-03 remains `RECOMMENDED_PENDING_TEAM_APPROVAL` | Backend 2 + DE |

The secrets come from the environment (B1: REQ-DE-23, Spec §14).

## 17. Local Deployment, Operations, and Recovery

Compose per developer; a VPS for demonstration and integration, and the final deployment is deferred. DE does not start migrations/deploy/root changes. Environment requirements: TD-AI-02 layout/mounts and Backend 2 integration, migrations/limited account from Backend, PG16/pg_trgm, Qdrant health, a pinned config, and capacity before the final approval. Local candidate prep does not wait for the final VPS purchase.

The design runbook order: verify source/manifest/hash/config/pattern → verify the test manifests and leakage → run the approved CLI/flow → inspect output/payload/vector/count → publish candidate evidence → after measurement and decision switch the alias. The real commands are `NOT_VERIFIED` until paths/CLI exist; no imagined command runs on production. Runbook order of the B1 services (C-DE-37; B1: BD-04): `models-init` ← `kb-init` ← `pipelines`, started with `docker compose --profile ai --profile pipelines up`; the root Compose is Backend 2's, and `rasid-ai` waits for `rasid-kb-init` (`service_completed_successfully`).

Restoring data from an approved backup → hash verify → load the exact config/model commit → build a new collection from the permitted sources through the leakage gate → verification and counts reconciliation and DS read compatibility → alias decision. The previous alias remains on any failure; a rollback to a previous collection needs a config/data compatibility check by DE, and there is no promise of automatic rollback. No Qdrant backup is assumed as a substitute for source/config. A second encrypted copy outside the primary machine at every data release is required per B/DE; RPO/RTO, any additional copy cadence, the restic tool and its keys, and the final resource consumption remain open until the verification/decision of their owners.

Operational delivery includes evidence, not assumed completion numbers: manifests, source registry, licence/scrub/leakage/calibration, versions, permissions, run/failure/restore results, the DS retrieval report, Backend CI/mount evidence, and the owners' decisions. The unavailability of test_egy or H-04 leaves the relevant path BLOCKED; it does not block documentation or independent tests.

## 18. Source Tracing and Decision Statuses

### 18.1 Decisions 1–43 One by One

All the following decisions are `APPROVED` per A/4; this does not approve the H extensions. The full source of each number is A/4 in [the architecture](../../docs/Rasid-Architecture-v1.0-Final.md). The linkage below is with the project §§7–8 requirements and their acceptance criteria and the task.md cards. Implementation is `NOT_VERIFIED`. The mark — means no DE implementation task; it does not drop the duties of respecting the boundaries.

| Decision | Meaning and impact on DE | Owner | Design | Tasks/compliance evidence |
|---|---|---|---|---|
| 1 | Local OCR inside Python; no image saved/inside a report | DS/Backend | §13 | DE-T-110 |
| 2 | scanId optional or direct text; client sharing is outside DE | Backend 1/clients | §11 | DE-T-001, DE-T-090 |
| 3 | An evaluation report with the system, data, and test versions; DE delivers versions and does not implement the report | DS/Backend 2; DE handoff | §6,15 | DE-T-081, DE-T-110 |
| 4 | polling/failure limits concern the client/Backend; they are not an SLA or pipeline retry | Backend 2/clients | §10,15 | DE-T-001 |
| 5 | Fixed source types and safe URL/title | DE payload; DS sources | §9 | DE-T-060 |
| 6 | Qdrant is DE's; pipelines writer; AI reader; no .NET/client | DE/DS | §2,9 | DE-T-062, DE-T-110 |
| 7 | DE chooses the embedding and shares the config; DS does not change it alone | DE | §9 | DE-T-063, DE-T-061, DE-T-064 |
| 8 | DS measures and DE decides the change after measurement | DE/DS | §9 | DE-T-061, DE-T-064 |
| 9 | Local Compose and a VPS for demonstration; final deployment deferred | All owners | §17 | DE-T-010, DE-T-120 |
| 10 | root Compose/env/CI are Backend 2's; each service's Dockerfile is at its owner | Backend 2/DE | §10 | DE-T-010, DE-T-071 |
| 11 | Android/Share Target and React as the iPhone alternative; no DE implementation | Flutter/React; `NOT_APPLICABLE_TO_DE` implementation | §2 | —; scope-boundary review |
| 12 | Real open/consented Arabic; no synthetic for all purposes | DE | §5,6 | DE-T-020, DE-T-021, DE-T-040, DE-T-041, DE-T-081 |
| 13 | The overall architecture is a shared source; design.md is DE's architecture; no fifth file | The owners; DE documentation | §1,18 | DE-T-000, DE-T-120 |
| 14 | DE owns the quality of all datasets; DS reports evaluation/baseline defects | DE/DS | §5,7,15 | DE-T-030, DE-T-081, DE-T-110 |
| 15 | Internal OCR with Scan and not returned to the client; no DE access to the scan | DS/Backend 1 | §11,13 | DE-T-001, DE-T-110 |
| 16 | Server-side cancellation; no remote cancellation guarantee; DE does not return results/facts | Backend 1/2 | §12,15 | DE-T-110 |
| 17 | consent for review and datasets; no image; only the anonymous ingested remains | Backend 1/UX/DE | §11 | DE-T-090, DE-T-110 |
| 18 | Android push/device token deletion by Backend; outside DE implementation | Flutter/Backend; `NOT_APPLICABLE_TO_DE` implementation | §2 | —; scope-boundary review |
| 19 | Backend scrub before storing a report; DE second review | Backend 1/DE | §8,11 | DE-T-050, DE-T-090 |
| 20 | The scanId text is taken by Backend without modification; or a direct scrubbed text | Backend 1; DE input contract | §11 | DE-T-001, DE-T-090 |
| 21 | DE patterns/tests and Backend 1 shared .NET/Python implementation | DE/Backend 1 | §8 | DE-T-050 |
| 22 | shared error.code; the new one is a Swagger change at Backend 2 | Backend 2; DE consumer | §10,15 | DE-T-001, DE-T-110 |
| 23 | primary domain/UTC/Completed; exclusions DE; period k Backend; anonymous history | Backend 1/2/DE | §12 | DE-T-011, DE-T-100, DE-T-101 |
| 24 | Account deletion deletes the non-ingested; the anonymous redacted accepted remains | Backend 1; DE eligibility | §11 | DE-T-090, DE-T-110 |
| 25 | DELETE Scan immediately; PendingReview is an independent copy; the snapshot is deleted after the decision | Backend 1 | §11 | DE-T-001, DE-T-110 |
| 26 | PostgreSQL orchestrator metadata only; Backend 2 root integration | DE/Backend 2 | §10 | DE-T-071 |
| 27 | internal GET/POST; datasetVersion optional baseline; Backend lifecycle | Backend 1/DE | §11 | DE-T-001, DE-T-090 |
| 28 | An independent snapshot allowlist; no raw report/phones/entities to DE; deletion after the decision | Backend 1 | §11 | DE-T-001, DE-T-090, DE-T-110 |
| 29 | A nine-field payload and the sourceType/title/url rules | DE; DS sources | §9 | DE-T-060 |
| 30 | SELECT facts and target CRUD only; DELETE+INSERT transaction | DE/Backend 1/2 | §12 | DE-T-011, DE-T-100, DE-T-110 |
| 31 | frozen test_open/test_egy; claim split; exact/near isolation; a version for every evaluation | DE/DS/Backend 2 CI | §4,6,8 | DE-T-032, DE-T-040, DE-T-041, DE-T-042, DE-T-080, DE-T-081, DE-T-090 |
| 32 | common regex subset and normalization; parity CI Backend 2 | DE/Backend 1/2 | §8 | DE-T-050, DE-T-110 |
| 33 | read-only config; collection/alias; AI startup and health; DE switch | DE/DS/Backend 2 | §9,16 | DE-T-063, DE-T-062, DE-T-080, DE-T-064, DE-T-110 |
| 34 | Data and backup outside Git; manifests/hashes in Git; read-only test; DVC optional | DE/Backend 2 CI | §6,10,17 | DE-T-031, DE-T-042, DE-T-111, DE-T-120 |
| 35 | The candidate allows DS to start immediately and the evaluation in parallel; a real Egyptian sample | DE/DS/the team | §9 | DE-T-063, DE-T-061 |
| 36 | rasid-ai alone uses the LLM API; retrieved sources and no fine-tuning; DE does not implement AI | DS | §13,15 | DE-T-110 |
| 37 | Minimum and disclosure; no identity/account; external OCR conditional on H-01 | DS/UX/Backend 2 | §13 | DE-T-110 |
| 38 | LLM budgets/retries/cache at the owners; their numbers are not moved to pipelines | DS/Backend 2 | §10,13 | DE-T-110 |
| 39 | DS baselines/ablation/calibration/reports; DE documented data; the production verdict open | DS; DE handoff | §6,15 | DE-T-081, DE-T-110 |
| 40 | Prefect 3.x verified pin; PG16/pg_trgm; Python CLI and wrapper | DE/Backend 2 CI | §10 | DE-T-070, DE-T-071, DE-T-110 |
| 41 | Arabic human source/license/attribution/provenance/scrub; the pending is outside every build | DE | §5,7 | DE-T-020, DE-T-021, DE-T-030 |
| 42 | 100 minimum and 200/150 targets; actual counts; no weak Test labels/artificial balance; eval sample | DE/DS | §6,9 | DE-T-040, DE-T-041, DE-T-061, DE-T-081 |
| 43 | local bge-m3 dense/cosine/1024 candidate; commit/license; final after eval/capacity | DE/DS; the team capacity | §9 | DE-T-063, DE-T-061, DE-T-064 |

### 18.2 H-01–H-08: Status, Gate, and Owner

| ID | Status | Owner | Implementation impact and approval | Design | Tasks |
|---|---|---|---|---|---|
| H-01 | `MANDATORY_SECURITY_REQUIREMENT` | DS enforcement; Backend 1/2; DE patterns/review | No external LLM/embedding before a fail-closed scrub; not an optional approval | §8,13 | DE-T-050, DE-T-110 |
| H-02 | `RECOMMENDED_PENDING_TEAM_APPROVAL` | Backend 1/2 | ScanJobs/BackgroundService not an Outbox; production scans after TD-BE-01; no DE access | §12,15 | DE-T-011, DE-T-110 |
| H-03 | `RECOMMENDED_PENDING_TEAM_APPROVAL` | Backend 1/2; DE affected | A versioned HMAC ledger and the completion transaction at Backend; TD-BE-02 blocks production trends only | §12 | DE-T-011, DE-T-100, DE-T-110 |
| H-04 | `RECOMMENDED_PENDING_TEAM_APPROVAL` | Backend 1 + DE | TD-DE-01 blocks report ingestion; the UUID namespace/GET limit/conflict must be published | §11 | DE-T-001, DE-T-090 |
| H-05 | `MANDATORY_SECURITY_REQUIREMENT` | DS/rasid-ai + Backend 2 network | No user URL fetching through DE; security evidence before Link activation | §13 | DE-T-110 |
| H-06 | `PROPOSED_PENDING_APPROVAL` | Backend 1/2 + DS + Flutter | image limits/TTL after the TD-BE-03 benchmark; no DE defaults | §13 | DE-T-110 |
| H-07 | `RECOMMENDED_PENDING_TEAM_APPROVAL` | DS + Backend 2 + UX/UI; DE affected | TD-DS-01 precedes nullable/unclassified and the riskLabel/report extension; no Unsure ground-truth | §6,12,15 | DE-T-001, DE-T-100, DE-T-110 |
| H-08 | `OPEN_QUESTION` | Backend 1/2 + UX/UI | TD-BE-04 Admin inheritance is unsettled; no DE change | §13,15 | DE-T-001 |

### 18.3 The Team Register: Every Entry and Its Effect

The status coding here is a semantic translation of the register, which does not use a unified enum; it does not represent a new approval decision. The TD status for an H follows the explicit status of that H in the original. The implementation/approval owner is mentioned, and the acceptance details of every task are in task.md.

| ID | Semantic status | Parties/approval | The blocked or non-blocked scope | Design | Tasks |
|---|---|---|---|---|---|
| TD-AI-01 | `OPEN_QUESTION` | Backend 2 + the team; DE/DS measurement | final model/VPS; does not block candidate prep | §9,17 | DE-T-061, DE-T-064, DE-T-120 |
| TD-AI-02 | `OPEN_QUESTION` | Backend 2 + DE + the tracks | layout/mounts/Windows before Compose; does not block independent functions or this authorized documentation folder | §10,16,17 | DE-T-010, DE-T-071 |
| TD-BE-01 | `RECOMMENDED_PENDING_TEAM_APPROVAL` | Backend 1/2 | H-02 production scans; Hangfire an alternative only, not a mixed baseline | §12,15 | DE-T-110 |
| TD-BE-02 | `RECOMMENDED_PENDING_TEAM_APPROVAL` | Backend 1/2 + DE | H-03 production facts; no right of access to the ledger | §12 | DE-T-011, DE-T-100, DE-T-110 |
| TD-BE-03 | `PROPOSED_PENDING_APPROVAL` | Backend 1/2 + DS + Flutter | H-06 image production benchmark; DE does not implement the image | §13 | DE-T-110 |
| TD-BE-04 | `OPEN_QUESTION` | Backend 1/2 + UX/UI | H-08 pages/permission tests only | §13,15 | DE-T-001 |
| TD-DE-01 | `RECOMMENDED_PENDING_TEAM_APPROVAL` | Backend 1 + DE | H-04 before reports and every safe retry; a published versioned contract | §11 | DE-T-001, DE-T-090 |
| TD-DE-02 | `OPEN_QUESTION` | DE + DS + UX/UI + the team | a protocol before Egypt collection; test_open allowed with a limitation | §4,6 | DE-T-041 |
| TD-DE-03 | `RECOMMENDED_PENDING_TEAM_APPROVAL` | Backend 2 + DE | k=5/min3 a suggestion; prevents production fixation, not measurement or development | §12 | DE-T-101 |
| TD-DE-04 | `OPEN_QUESTION — NON_BLOCKING` | DS + DE | A non-blocking acknowledgment/objection to 41–43; an objection through A/12 | §15,18 | DE-T-081, DE-T-120 |
| TD-DS-01 | `RECOMMENDED_PENDING_TEAM_APPROVAL` | DS + Backend 2 + React 2 + UX/UI + DE | H-07 final quality/dashboard production; a published contract | §6,12,15 | DE-T-001, DE-T-100, DE-T-110 |
| TD-DS-02 | `OPEN_QUESTION — NON_BLOCKING` | DS + Backend 2 + UX/UI | baseline production verdict only; does not block the data handoff | §6,15 | DE-T-081 |
| TD-DS-03 | `OPEN_QUESTION — EXTERNAL_OCR_BLOCKED` | DS + Backend 2 + Flutter + UX/UI | local OCR baseline; an external exception only | §13 | DE-T-110 |
| TD-RF-01 | `OPEN_QUESTION` | UX/UI + React/Flutter + Backend 1 + DE | disclosure of the retention of aggregates before the release privacy review only | §13,17 | DE-T-120 |
| TD-RF-02 | `OPEN_QUESTION — NON_BLOCKING` | React/Flutter + UX/UI + Backend 2 + DS | server-side cancellation text without a remote promise; no DE implementation | §15 | DE-T-001 |
| TD-SP-01 | `MANDATORY_SECURITY_REQUIREMENT` | Backend 1/2 + DS + DE + UX/UI | H-01 is non-bypassable; patterns/failure/disclosure evidence | §8,13 | DE-T-050, DE-T-110 |
| TD-SP-02 | `MANDATORY_SECURITY_REQUIREMENT` | DS + Backend 2/Infrastructure | H-05 transport/network evidence before fetching | §13 | DE-T-110 |
| TD-SP-03 | `OPEN_QUESTION` | DS + Backend 2 + UX/UI + Security/Privacy | every provider after retention/training/location review; does not block local embedding | §13 | DE-T-110 |
| TD-X-01 | `APPROVED_RULE / CONFIRMATION_PENDING` | Backend 1/2 + DE + React 2 | The rule 23/30/C77 is settled; confirmation that there is no conflicting merge, and no new architectural approval | §12 | DE-T-100 |
| TD-X-02 | `OPEN_QUESTION — NON_BLOCKING` | Backend 1/2 + UX/UI + Security/Privacy | only the Completed TTL is blocked; no invented retention | §11 | DE-T-001, DE-T-090 |

### 18.4 Source Ambiguity and Limits of Inference

| Item | The supported interpretation and what remains open | Owner/implementation impact |
|---|---|---|
| Decision 27 vs the A/6 table and H-04 | The baseline version optional is approved; required Ingested and UUID/retry are pending additions; do not copy the table status as an authorization. B1 now proposes values for the GET limit/pagination, the deletion race, and the 400/404/409 behavior (§11.2), recorded as pending inputs (`B1_PROPOSED_PENDING_TEAM_REVIEW`; H-04 is unchanged). The value of `RasidReportNamespace` is fixed by DE at implementation and documented in this document as `16dee9a1-5b6c-4112-a05f-6f323ff0441a`. | Backend 1 + DE; DE-T-090 blocked |
| nullable category and unclassifiedCount in A/6,8 vs H-07 | The proposed design is kept, but H-07 is pending; no migration or new API before the contract. The DDL proposed by B1 (§12) stays behind H-07. | Backend 1/2 + DS/UX; DE-T-100 affected production blocked |
| initial claims_current in 43 vs switch after measurement in 33 | A local candidate is allowed to start in parallel after validation/initial measurement; the final promotion has its evidence/capacity; no raising a candidate to production | DE/DS/Backend 2; DE-T-063 and DE-T-062 do not wait for the final; DE-T-064 guards the promotion |
| The same modelSlug with a new model commit | The rule is one naming with the requirement of a new collection; no approved naming suffix | DE + DS/Backend 2 through A/12; blocks this type of switch only |
| collection fields/record IDs/manifest serialization | The intent is documented; the wire type details, limits, and IDs for non-reports are unpublished. B1 proposes `payload-schema.json` and `UUIDv5(RasidKbNamespace, ...)` for points other than reports (§9.1), approved by Data Science as a shared contract; the namespace value is frozen as `2410ed76-05e7-4124-be8f-5faabf946553` (Independent Artifact Review and X-12 remain pending/open). | DE and the contract owners; the proposed validator/schema is reviewed before integration |
| report deletion during upsert/outcome | The source does not specify handling of the deletion race/404 or cleaning a point after it; no policy is invented. B1 proposes that a `404` on `Ingested` deletes the point and the staging copy (§11.2), pending team approval (X-12). | Backend 1 + DE; settled within DE-T-001/090 before operation |
| Rejected status and the phrase that no rejected report remains | No content after rejection; the status remains per 25/ReportSummary and is deleted by account deletion; any other dispute remains with the owner | Backend 1; lifecycle tests before DE-T-090 |
| 0.90 heuristic and the comparison boundary | ≥ in the near-duplicate section and "exceeds" in the explanation; the track instructions say ≥ temporarily; calibration establishes the precision and the boundary cases | DE-T-032; no final threshold before measurement |
| C25/C75/C83 and others are historical | The current text and 40/C69 and C77 and C89 govern; no Airflow choice or shortener at fact or Outbox from a canceled history | No change to the source; DE-T-000/001 review the semantics |
| The alias exception of `rasid-kb-init` (C-DE-11) | §9.3 item 3 and the alias bullet in AGENTS §3 require a local alias after the validity of the collection/data and an initial measurement, and Decision 6 / §9.2 make `rasid-pipelines` the only creator/writer. B1's `rasid-kb-init` (a DE component) creates the collection and the `claims_current` alias when absent, on an empty candidate collection, so that an empty Qdrant does not leave `rasid-ai` `degraded`. The supported interpretation: a create-only exception declared by DE as the alias owner (Decision 33), labeled "non-production candidate"; it never moves an existing alias; every production promotion remains DE-T-064. It modifies the alias bullet in AGENTS §3, and the AGENTS §6 line is untouched. Status `B1_PROPOSED_PENDING_TEAM_REVIEW`; open to objection through A/12. | DE + DS/Backend 2 through A/12; the gating of DE-T-062 (creation) and DE-T-064 (promotion) is unchanged |
| The regex dialect (C-DE-05) | §8.2 and DE-FR-009 say "without variable-length lookbehind or special flags"; B1's rules forbid lookahead/lookbehind of any kind, backreferences, and other features because of `NonBacktracking`. The supported interpretation: the narrower rule prevails; the older line is preserved verbatim in AGENTS §5. Alef unification moved from a normalization step into the regex itself (`[اأإآ]`) (C-DE-03). | DE + Backend 1/2 (parity CI); DE-T-050 |
| The scope of CI (C-DE-08/09) | An earlier wording attributed hash/leakage checks to CI. Corrected: CI runs only `verify-manifests --manifests-only` (structure, immutability, hash non-duplication, and the presence of the leakage-report digest) and does not check content overlap because the data is outside Git; `verify-data` runs on the machine holding the data and its digest is pinned in Git; DE-T-042 before every build is never bypassed. The read-only part of the earlier wording is kept as is because the change specification does not address it, and it remains `NOT_VERIFIED`. | Backend 2 + DE; DE-T-031, DE-T-042 |
| B1 initial numbers vs the "no default" statements | §10 states that scheduler/interval/retry/batch values are not approved and no operational default is set, and project DE-FR-017 states that no pagination or auth header is invented. B1 now gives initial values (the 15-minute schedule, the last two UTC days, GET `limit` 100/500, `X-Service-Key`), recorded as initial values from B1 pending team review (X-12), measured, and not defaults approved by DE; the original statements are kept. B1 gave no retry numbers and no per-cycle iteration cap; they are initial configuration values and none is invented here. | The team (X-12) + DE + Backend 1 |
| The staging copy of ingested reports (C-DE-22) | A versioned copy of the report text kept to rebuild the collection. No retention period or TTL is defined and none is invented; user consent must cover a report entering a dataset (X-05, owned by UX); TD-X-02 remains open. | Backend 1 + UX + Security/Privacy; DE-T-090 blocked |
| The project scope list vs the DE deliverables (C-DE-36) | `project.md §6` (inside scope) does not name `rasid-kb-init` or the `rasid-models` volume, which C-DE-36/11/12 make DE deliverables or dependencies; the change specification does not ask to edit §6, so it was left unchanged. It remains open for the owner to decide whether the scope list should name them. | DE |
| The bilingual output request (C-DE-43, `OPEN_QUESTION`, for information only) | Backend requested (2026-12-09) a `CHG` making `rasid-ai` return `summary` and `reasons` in Arabic and English. This is a change for DS/Backend, with no execution impact on DE: no new task, no new payload field (no `title_en`), and no change to the embeddings or Qdrant. Backend's question about `KnowledgeBase` titles: `title` is a payload field that DE fills from the source (Decision 29), **fixed, not generated**, and its sources are Arabic (AD-41), so it stays in the source language without machine translation. The `UserReports` title is a fixed generic sentence (Decision 29), and Backend proposes translating it by `type`. **Agreement with Backend (2026-12-10):** `KnowledgeBase` is in the source language without translation and without `title_en`, and `UserReports` is translated by Backend by `type`. Recorded here only, with no change to the payload. | DS/Backend; no DE impact |

The VPS/image plan numbers, restic, the shortener source, and the Prefect minor version are not verified here; this is an audit of the local source and not an external verification or a license to use. An unverified source is outside the builds. Items not owned by DE remain external dependencies, not implementation tasks on the DE team.

### 18.5 B1 Decisions Affecting DE

The decisions of Backend 1 (B1) below carry the status `B1_PROPOSED_PENDING_TEAM_REVIEW` unless stated otherwise (official team approval = X-12, still pending). They do not change decisions 1–43 or the states of H-01..H-08 and TD-*. The source tags are as given in the change specification; rows citing a Master Spec version and date were verified against the Backend files at that date (v1.2.1 on 2026-12-17; v1.2.2 on 2026-12-19), and the rows without such a citation keep `NOT_VERIFIED` against the Backend files. Every row was re-verified 2026-12-20 against the same v1.2.2 and v1.2.1-era blobs (unchanged on `origin/main` `a14443a`).

| Item | Subject | Status | Design | Tasks |
|---|---|---|---|---|
| BD-04 | The profiles `core`/`ai`/`pipelines` (C-DE-37) | `B1_PROPOSED_PENDING_TEAM_REVIEW` | §10,15,17 | DE-T-010, DE-T-071 |
| BD-06 | The choice `multilingual-e5-small` and its prefixes — required by BD-06 when e5-small is chosen, field names a DS/DE decision, the AI loader now requires all four shared fields `modelId`/`version`/`modelSlug`/`vectorSize` (re-verified 2026-12-20 at `origin/main` `a14443a`; `queryPrefix`/`passagePrefix` still not read) so the integration gap stays `OPEN_QUESTION` (C-DE-13); the B1 VPS estimate (unmeasured): KVM 2 suffices provided `multilingual-e5-small`; with `bge-m3` the need is near 8 GB or more, so an actual measurement is required before approval; TD-AI-01 remains open (C-DE-15) | `B1_PROPOSED_PENDING_TEAM_REVIEW` | §9.2,17 | DE-T-063, DE-T-061, DE-T-064 |
| BD-50..59 | The trends items, all described in Master Spec v1.2.2 §3.5 (verified 2026-12-19): BD-50 (H-03 ledger HMAC-SHA-256, pending X-12), BD-51 (no purge in v1), BD-52 (PSL registrable domain, lowercase), BD-53 (H-07 byCategory/unclassifiedCount/byDay/topDomains 10, pending X-12), BD-54 (`from/to` UTC, maximum 366 days, default last 30, `from ≤ to` else `400`), BD-55 (`RASID_TRENDS_MIN_K=5`, refuses below 3; C-DE-33), BD-56 (the aggregate DDL, C-DE-28), BD-57 (the permissions, C-DE-26), BD-58/59 (the transaction/`READ_COMMITTED_SNAPSHOT`, C-DE-30) | `B1_PROPOSED_PENDING_TEAM_REVIEW` | §12 | DE-T-011, DE-T-100, DE-T-101 |
| BD-60 | The GET accepted `limit` and the schedule (C-DE-17) | `B1_PROPOSED_PENDING_TEAM_REVIEW` | §4.2,11.2 | DE-T-090 |
| BD-65 | Account deletion: `DELETE /api/users/me/data` deletes the account and all non-ingested data; the last Admin cannot be deleted (`409`) — Master Spec v1.2.2 §3.6, verified 2026-12-19, closing AD-24 | `B1_PROPOSED_PENDING_TEAM_REVIEW` | — | — |
| BD-86 | The networks and `rasid-pipelines` without general egress (C-DE-38) | `B1_PROPOSED_PENDING_TEAM_REVIEW` | §3,10,15 | DE-T-071, DE-T-110 |
| BD-87 | `rasid-kb-init` (C-DE-11) | `B1_PROPOSED_PENDING_TEAM_REVIEW`; open to objection through A/12 | §3,9.3,18.4 | DE-T-062 |
| BD-88 | The `rasid-models` volume (`HF_HOME=/models`, read-only on `rasid-ai` and `rasid-pipelines`, both offline), `rasid-models-init` (profile `ai`), and `ai/scripts/fetch_models` — DS's script covering **all** assets (embeddings + OCR engine assets) with a pinned revision per model — plus the `rasid-ai` root filesystem `read_only: true` with `tmpfs` write paths; the Compose wiring is Backend 2's (C-DE-12) | `B1_PROPOSED_PENDING_TEAM_REVIEW` | §2.2,3,9.2 | DE-T-063 |
| BD-90 | Overlap policy for match merging (D15): collect all matches from all patterns on the **normalized** text; sort by start ascending, then match length descending, then pattern-file order; merge any two matches sharing at least one character into one span, transitively (A↔B and B↔C = one span), while adjacent non-overlapping spans stay separate; the merged span's placeholder = the placeholder of the first match in that order (no placeholder-type priority); span bounds on the original text (diacritics/tatweel inside the span are removed with it) — refines C-DE-03/04/06 (Master Spec v1.2.2 §3.9, verified 2026-12-19) | `B1_PROPOSED_PENDING_TEAM_REVIEW` | §8.2 | DE-T-050 |
| BD-91 | Python reference CLI contract: `pii-cases --json [--patterns PATH] [--cases PATH]`, Python 3.11+ standard library only, no network/keys, deterministic; stdout JSON only `{ patternsVersion, total, passed, failed, results: [ { id, actual, pass } ] }` in `cases.json` order; stderr diagnostics without input/output text; exit codes `0` all passed, `1` any failure (full JSON still printed), `2` usage/file/JSON/schema error (stdout empty); the Backend 2 parity gate compares `actual` literally against .NET and `expected` (C-DE-07; Master Spec v1.2.2 §3.9 and §15.3, verified 2026-12-19) | `B1_PROPOSED_PENDING_TEAM_REVIEW` | §8.2 | DE-T-050, DE-T-110 |
| BD-92 | `digits_to_ascii` scope v1: ASCII (`0-9`) and Arabic-Indic (`٠-٩`) and Persian (`۰-۹`) **only**; Devanagari (`०-९`) stays outside v1 as a **known gap** recorded as a false-negative case in `cases.json` (C-DE-03/06; Master Spec v1.2.2 §3.9, verified 2026-12-19) | `B1_PROPOSED_PENDING_TEAM_REVIEW` | §8.2 | DE-T-050 |
| BD-93 | Zero-length matches fail closed: a pattern matching an empty string fails loading with a message carrying only its `id` (and the API refuses to start in Production), and a runtime zero-length match raises `ScrubFailedException` instead of silent ignore (C-DE-01/05/07; Master Spec v1.2.2 §3.9, verified 2026-12-19) | `B1_PROPOSED_PENDING_TEAM_REVIEW` | §8.2 | DE-T-050 |
| CHG-03 | `GET /internal/reports/accepted?limit=` + `X-Pending-Count`; reason: a maximum per transfer; affected track: DE — Master Spec v1.2.2 §16, verified 2026-12-19 | `B1_PROPOSED_PENDING_TEAM_REVIEW` (notification to all before merge per Spec §16) | — | — |
| X-02 | The ownership of Threat Feeds (C-DE-41); the Master Spec §17 records a DS/DE inclination toward option (b) — periodic download of the lists by DE, read locally by `rasid-ai` — as a preference only, not an approval | `OPEN_QUESTION` | §13 | No task |
| X-07 | The `test_egy` protocol (TD-DE-02) | `OPEN_QUESTION` | §4.3,6 | DE-T-041 |
| X-08 | Source licences (C-DE-42): all candidates are `NOT_VERIFIED` and the licence review is the first task; if AraFacts is excluded the KB has no fact-checks, and it is not filled with a translator or a generator | `OPEN_QUESTION` | §5 | DE-T-020, DE-T-021 |
| X-12 | The official team approval of H-04 and H-07 (and of the B1 values); the Master Spec §17 wording covers H-04/H-07 (and H-02/H-03 from Backend's side), and whether X-12 also constitutes the team review of all B1 values (BE-T-001) is an unresolved team-process question, recorded without changing this interpretation | `OPEN_QUESTION` | §11.2,12 | DE-T-090, DE-T-100 |

## 19. traceability and Design Acceptance

project §§7–8 records 27 DE-FR and 10 DE-NFR with the source, owner, design, tasks, and acceptance. task §6 reflects them, and the §4 graph is built on the explicit dependencies. Sections 2–17 cover every component with tasks: source 020/021; transforms 030/050; versions 031; duplicate 032; test 040/041/042; payload 060; candidate 063/062; retrieval 061; promotion 064; CLI/infra 070/071; KB 080; baseline/prompts 081; reports 090; trends/k 100/101; QA/recovery/readiness 110/111/120 (all numbers under the DE-T- prefix). Documentation acceptance does not prove implementation; the dated verification results are in task §8.
