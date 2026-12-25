# Rasid | راصد — Data Engineering Backlog

## 1. Status Rules and Evidence

| Field | Value |
|---|---|
| Version/date | 1.2 / 2026-12-23 |
| Documentation status | ARCHITECTURALLY_SPECIFIED with source gates; validation in §8 |
| Implementation status | The historical inspections (2026-11-03 and 2026-12-11) found no implementation artifacts in their inspected workspace; the 2026-12-17 official repository inspection found Backend and AI implementation outside DE ownership and no DE implementation artifacts (§8); re-verified 2026-12-20 (`backend/` .NET solution and `ai/` implementation present; `data-platform/` and `contracts/pii/` absent); external DE implementation `NOT_VERIFIED`; DE-T-050 is DONE per its DE-only Definition of Done, while the remaining Data Platform implementation remains `NOT_VERIFIED` or `BLOCKED` according to its external dependencies |
| Task count | 29 unique tasks; 24 preserved original IDs and 5 additions to close proven gaps |

The statuses are TODO/IN_PROGRESS/BLOCKED/DONE/CANCELLED. P0 is a critical security/gate, P1 a foundation, P2 integration and operation, P3 improvement: local planning priorities, not source approvals. TODO means not executed and possibly waiting on a dependency; BLOCKED is a specific external gate; DONE needs evidence. DE-T-000 is DONE for the inspection of the current documents, DE-T-072 is DONE for the delivered DE CI workflow, and DE-T-050 is DONE for the delivered PII artifacts/handoff and the DS-approved Privacy Disposition Register; none of them proves the execution of any pipeline.

The Dependencies below are hard prerequisites for closing the full delivery; preparing independent functions/contracts before them is allowed if it does not call for permissions, data, or a blocked decision. The conditional dependencies mentioned for the suites do not block the unaffected subsets, and a suite may not be declared complete while skipped. All references are to design § and to [project.md](project.md); the authorities are [the architecture](../../docs/Rasid-Architecture-v1.0-Final.md) and [the register](../../docs/Rasid-Team-Decisions-Register.md).

## 2. Execution Order and Delivery Phases

| Phase | Tasks | Work posture |
|---|---|---|
| 0 baseline | DE-T-000, DE-T-001 | inventory DONE; the external contracts BLOCKED |
| 1 prereqs | DE-T-010, DE-T-011 | layout/SQL external BLOCKED |
| 2 sources | DE-T-020, DE-T-021 | acceptance rules then evidence |
| 3 independent early | DE-T-050, DE-T-060, DE-T-063, DE-T-070, DE-T-031 | no waiting for the final model or a Test Set for the pure structure |
| 4 transforms/calibration/test | DE-T-030, DE-T-032, DE-T-040, DE-T-041, DE-T-042 | Egypt BLOCKED; manifest/gate before every build |
| 5 infra/candidate | DE-T-071, DE-T-062 | runtime after layout; no final-approval prerequisite |
| 6 builds | DE-T-080, DE-T-081 | KB and baseline/prompts after the preventive gate |
| 7 selection/promotion | DE-T-061, DE-T-064 | measurement then a final decision then the alias |
| 8 reports/trends | DE-T-090, DE-T-100, DE-T-101 | H-04 blocked; pure trends and measurement do not wait for the fixation of k |
| 9 QA/readiness | DE-T-110, DE-T-111, DE-T-120, DE-T-072 | evidence for every subset; full readiness needs all the paths |

The phases are overlapping work groups, not additional edges; the only order of hard dependencies is in the cards and the diagram. No Phase4→PII cycle and no final model→initial candidate cycle.

## 3. Implementation Cards

#### DE-T-000 — Fixing the documentation inventory and the execution limits

- **Goal and description:** Fixing the documentation inventory and the execution limits; the specific result is in the outputs and acceptance below.
- **Priority / Status / Owner:** P0 / `DONE` / Data Engineering.
- **Dependencies:** None.
- **Inputs:** The two originals and the four documents; permission to read the workspace.
- **Outputs:** A dated inventory, the hashes of the two sources, and evidence of the inspection limits inside §8.
- **Steps:** Verify the root; read the two originals in full; inspect the files/Git/artifacts; separate the source from the implementation.
- **Acceptance:** The inspection proves what exists in this workspace only; no claim about an external repository that is not available.
- **Verification:** rg --files --hidden and Git rev-parse/status and SHA-256; evidence in §8.
- **Requirements:** DE-FR-025.
- **Source / Design:** 6, 10, 23, 26, 30, 33, 40; all sources; design §1,18.
- **Blocking condition / Approval:** Complete as an inspection of the documentation space; the absence of an implementation repository keeps its contracts and implementation NOT_VERIFIED and does not turn application tasks into DONE.

#### DE-T-001 — Comparing the published contracts and recording the ambiguity

- **Goal and description:** Comparing the published contracts and recording the ambiguity; the specific result is in the outputs and acceptance below.
- **Priority / Status / Owner:** P1 / `BLOCKED` / DE; Backend 1/2 and DS provide the contracts.
- **Dependencies:** DE-T-000.
- **Inputs:** Internal/public OpenAPI, SQL schema, and config/payload agreements from the owners; `../../docs/backend/Rasid-Backend-Master-Spec.md` (v1.2.2; a supplementary integration input; B1).
- **Outputs:** A contract matrix with source/status/owner/affected tracks and the required resolution.
- **Steps:** Compare baseline 27 and H-04; nullable H-07; the report deletion race; payload types/IDs; the local alias; retention; do not settle with an invented architecture. Record what B1 closed (the namespace, the GET limit/pagination, the deletion race, and the 400/404/409 behavior) as pending inputs (`B1_PROPOSED_PENDING_TEAM_REVIEW`; official approval X-12), without resolving them or promoting H-04.
- **Acceptance:** Every difference has a decision, an owner, and evidence; the namespace/pagination/conflict/race are known before report integration; do not add an unpublished field.
- **Verification:** A comparison of versioned documents and a review by the contract owner; no reading of Reports/Jobs/Ledger.
- **Requirements:** DE-FR-017, DE-FR-018, DE-FR-027, DE-NFR-010.
- **Source / Design:** 20, 22, 24, 25, 27, 28, 29, 30, 33; H-04/H-07/H-08; TD-X-02; design §9,11,12,15,18.
- **Blocking condition / Approval:** The executable contracts are absent; the current documentation preserves the ambiguity and does not count as a resolution; the B1 values are recorded as pending and H-04 remains `RECOMMENDED_PENDING_TEAM_APPROVAL`.

#### DE-T-010 — Settling the layout, storage, and integration handoff

- **Goal and description:** Settling the layout, storage, and integration handoff; the specific result is in the outputs and acceptance below.
- **Priority / Status / Owner:** P1 / `BLOCKED` / Backend 2 + Data Engineering.
- **Dependencies:** DE-T-000.
- **Inputs:** TD-AI-02 and the proposals for Windows/WSL2/volumes/config/data storage; the B1 values for the profiles (`core`/`ai`/`pipelines`), the separate networks, the `rasid-models` volume, the `/data` path inside the container, and the separate `:ro` mount of Test Sets (C-DE-10, 12, 37..39; `B1_PROPOSED_PENDING_TEAM_REVIEW`).
- **Outputs:** A decision on paths/mounts and ownership and read-only config/Test Sets and the integration handoff.
- **Steps:** Review the proposals and the technical evidence at implementation time; agree on an equivalent alternative if needed; Backend 2 implements the root Compose/env/CI.
- **Acceptance:** A documented decision, not an implicit approval; the Python CLI/docker compose are valid for the agreed environment; no root change by DE.
- **Verification:** A review of the TD-AI-02 decision and the mount/Windows integration evidence from Backend 2.
- **Requirements:** DE-NFR-010.
- **Source / Design:** 9, 10, 26, 33, 34, 40; TD-AI-02; design §10,16,17.
- **Blocking condition / Approval:** TD-AI-02 is open; it does not block candidate measurement or the design of independent functions; the documentation folder is authorized by the user and does not approve the data-platform layout.

#### DE-T-011 — Proving the SQL schema and least privileges

- **Goal and description:** Proving the SQL schema and least privileges; the specific result is in the outputs and acceptance below.
- **Priority / Status / Owner:** P0 / `BLOCKED` / DE; Backend 1 schema and Backend 2 provisioning.
- **Dependencies:** DE-T-000.
- **Inputs:** Applied migrations, a limited account, and grant evidence from Backend; the DDL (`ScanTrendFacts` and the two aggregate tables), the `rasid_pipelines` login, and `READ_COMMITTED_SNAPSHOT` (C-DE-26..28; `B1_PROPOSED_PENDING_TEAM_REVIEW`).
- **Outputs:** A schema/permissions handoff and a documented denial list.
- **Steps:** Verify SELECT facts and target CRUD; review day/category/verdict/domain; obtain the rejection of fact writes and of the other tables in a test environment owned by Backend.
- **Acceptance:** No Reports/ScanJobs/Ledger content; no invented columns; no DDL by DE; nullable H-07 needs the contract.
- **Verification:** Grant inspection or tests executed by the DB owner; a schema review without extracting forbidden rows; the `rasid_pipelines` login fails on SELECT from `Reports` and on INSERT into `ScanTrendFacts` (C-DE-26).
- **Requirements:** DE-FR-019, DE-FR-021, DE-NFR-004.
- **Source / Design:** 23, 30; H-03/H-07; TD-BE-02; design §2,12,14.
- **Blocking condition / Approval:** No migrations/account; production facts wait for H-03; this does not prevent defining pure aggregation.

#### DE-T-020 — Source Registry and the source acceptance gate

- **Goal and description:** Source Registry and the source acceptance gate; the specific result is in the outputs and acceptance below.
- **Priority / Status / Owner:** P1 / `DONE` / Data Engineering.
- **Dependencies:** DE-T-000.
- **Inputs:** Rules 12/41; the metadata meaning from B/DE; a storage path when approved.
- **Outputs:** A versioned registry with evidence/accept/reject/defer states and acceptance tests.
- **Steps:** Design clear local metadata, not new APIs; record source/license/attribution/version/provenance/quality/status and scrub; block the pending source.
- **Acceptance:** Every used source has complete evidence; the missing is excluded from every build; no layout approval is needed to define the acceptance rules.
- **Verification:** Complete/incomplete acceptance/rejection cases; a review of the evidence and the licence source.
- **Requirements:** DE-FR-001, DE-FR-002.
- **Source / Design:** 12, 14, 41; design §5,7.
- **Blocking condition / Approval:** No acceptance without evidence; the actual path needs the owner's agreement before shared implementation files.
- **Implementation / Closure Evidence (2026-12-24):** Implemented the provisional local Source Registry using the 13 Design §5 fields with `REGISTRY_SCHEMA_VERSION = "1.0.0"`; implemented a pure fail-closed acceptance gate with `ACCEPTED`, `REJECTED`, and `DEFERRED`; added 51 tests (full suite: 280 tests OK on Python 3.9.6 and Python 3.11.18); PR #133 merged into `main` — https://github.com/Ali-Ahmed-Farag/Rasid/pull/133 (feature commit `15e4fca6cd5468fd0dd17db0ab7e3c08e0cdf721`, merge commit `ff837ca109d5cc84de8846c2afe7cd8af388f0da`, merge date 2026-12-24).

#### DE-T-021 — Verifying candidates, origin, and licence

- **Goal and description:** Verifying candidates, origin, and licence; the specific result is in the outputs and acceptance below.
- **Priority / Status / Owner:** P0 / `DONE` / Data Engineering.
- **Dependencies:** DE-T-020.
- **Inputs:** The original sources of AraFacts/Matsda2sh/AFND/VERA-ARAB/ASLC-448/Arabic SMS.
- **Outputs:** Source evidence and specific use decisions for every purpose; no loaded data in Git.
- **Steps:** Verify the description/count/version/licence/redistribution/attribution and the human-written Arabic origin; AFND is a baseline with a split by source, not a Test Set; review all the pending candidates.
- **Acceptance:** No use of a licence mentioned architecturally as final evidence; no test_egy collection without TD-DE-02; no fabricated samples.
- **Verification:** Verification of the primary source/licence and a review of the allowed examples and scrub; save refs/hashes per the policy.
- **Requirements:** DE-FR-001, DE-FR-002, DE-FR-008.
- **Source / Design:** 12, 41, 42; B/DE candidates; design §5,6.
- **Blocking condition / Approval:** An ambiguous source is excluded; the absence of a source does not prevent verifying other sources.
- **Closure (2026-12-25):** Closed `DONE` by owner-approved source selection (licence/origin/usage-rights/provenance verification for the selected sources confirmed by the task owner as already completed; recorded without reopening). **AraFacts is the selected primary Knowledge Base source** at pinned revision `a33b6be24c79b6df9b472ee1bbc57bf9a40b4917`, file `data/train-00000-of-00001-09119bcab074e0b9.parquet`, SHA-256 `01e06be3ca6d28124102c00f36006f00a1870e728a00dd414b5a9189cecded61` (6,222 records; field/component scrub audits and the 16-test URL provenance validator recorded in the local review). **AFND is selected for Baseline use only** (never a Test Set; 606,912 records, 606,840 scrub-passing, 72 excluded). Matsda2sh, VERA-ARAB, ASLC-448, and Arabic SMS remain unselected. Full DE suite: 296 tests OK.
- **Evidence Review (2026-12-24, in progress):** Primary-source evidence review completed and documented in the local-only file `data-engineering/docs/DE-T-021-source-review.md` (ignored via `.git/info/exclude`; not published). **No candidate is accepted.** AraFacts `DEFERRED` (authors' GitLab documents 6,121 on 22/02/2021 → 6,222 on 01/03/2021 → 18,598 on 23/06/2024 across 5 sites, dataset licence CC BY-NC 4.0 in the authors' repo — paper licence not substituted; HF mirror shows a 4,672-row/3-source subset); AFND `DEFERRED` (606,912 articles, 134 anonymized sites, CC BY 4.0, source-level weak supervision and class imbalance; Baseline-only direction, never a Test Set); VERA-ARAB `DEFERRED` (~20,000 tweets, ~13,000 users, 884 claims, user/spatiotemporal metadata; current X redistribution/retention/geo limits at https://docs.x.com/developer-terms/policy unresolved); ASLC-448 `DEFERRED` (V4 paper-linked vs current V5, divergent TTS descriptions — Microsoft Edge Neural TTS in the paper vs OpenAI TTS API on the V5 page — synthetic constructed texts with human linguistic validation; hand-written synthetic text is an `OPEN_QUESTION` under Decision 41, never a real Test Set substitute); Matsda2sh `DEFERRED` (3,133 HF records, uploader-declared Apache-2.0 with research-only disclaimer, original platform rights/scraping permission unproven, platform site unreachable in review); Arabic SMS `DEFERRED` (README 495 vs metadata.yml 494 rows, GPL-3.0 declared, collection origin/consent unproven, high PII risk). Remaining: target-version and NC-scope decisions (AraFacts), attribution/quality/split-by-source/scrub (AFND), current X-terms compatibility (VERA-ARAB), policy ruling on synthetic text (ASLC-448), platform rights (Matsda2sh), and provenance/consent/GPL-scope/PII audit (Arabic SMS); TD-DE-02 still blocks any test_egy collection and TD-AI-02 remains open. Registry/Gate findings recorded without code changes: no independent Origin value for hand-written synthetic text (`OTHER` conflates it with unknown), `build_eligible` is a single general decision rather than per-purpose, and `original human-written Arabic` needs an official clarification for synthetic texts.

#### DE-T-030 — Deterministic cleaning, normalization, and quality transforms

- **Goal and description:** Deterministic cleaning, normalization, and quality transforms; the specific result is in the outputs and acceptance below.
- **Priority / Status / Owner:** P1 / `TODO` / Data Engineering.
- **Dependencies:** DE-T-020, DE-T-050.
- **Inputs:** Versioned patterns; the source rules; a declared local schema; safe fixtures.
- **Outputs:** Independent functions, quality reports, and processing lineage.
- **Steps:** Apply the normalization/scrub order and the check; required fields/language/origin/licence/labels; isolate the outputs of the purposes; no raw logs.
- **Acceptance:** The same inputs/config give the same transforms; an invalid source/record does not reach the build; quarantine/retention are not invented.
- **Verification:** Unit cases and failure paths and log inspection; no generated data in place of a real dataset.
- **Requirements:** DE-FR-002, DE-FR-005, DE-FR-016, DE-NFR-005.
- **Source / Design:** 14, 32, 40, 41; H-01 DE limits; design §7,8,10.
- **Blocking condition / Approval:** A local implementation does not count as enforcing H-01 inside AI; publishing paths/shared schema waits for agreement if affected.

#### DE-T-031 — Copy, manifest, SHA-256, and restore tools

- **Goal and description:** Copy, manifest, SHA-256, and restore tools; the specific result is in the outputs and acceptance below.
- **Priority / Status / Owner:** P1 / `TODO` / Data Engineering.
- **Dependencies:** DE-T-000.
- **Inputs:** Decision 34; the documented local serialization; the approved storage at operation.
- **Outputs:** A manifest/hash toolkit, immutable copies, and a restore plan with evidence.
- **Steps:** Compute the hash of every file; record source/schema/processing/config evidence; the data is outside Git; verify modification; provide a second encrypted copy outside the primary machine at every release; determine the copy location, key storage, and mount with the owner; restic is a proposal only. `verify-manifests` has two modes: `--manifests-only` for CI (manifest structure, version immutability, no hash duplication across manifests, and the presence of the leakage-report digest; no network and no data; a non-zero exit code on failure) and `verify-data` on the machine that holds the data (exact + n-gram + embedding + hash recomputation), whose leakage-report digest is pinned in Git (C-DE-08; B1: REQ-DE-24, Spec §15.3).
- **Acceptance:** Verification detects any file swap; no overwrite of a version; restore matches the hashes; the existence of a second encrypted copy for every release is proven; Test Sets are read-only (a separate `:ro` mount, C-DE-10); CI does not check content overlap (the data is outside Git), and both modes of `verify-manifests` are verified (C-DE-09).
- **Verification:** A hash-change test and re-verification; an actual restore when approved storage is available.
- **Requirements:** DE-FR-004, DE-FR-025, DE-NFR-002, DE-NFR-008.
- **Source / Design:** 31, 34; B/DE backup; design §6,10,17.
- **Blocking condition / Approval:** The tools do not wait for a complete dataset; deployment paths/backup policy wait for DE/Backend 2; no full DONE without the required restore evidence.

#### DE-T-032 — Duplicate detection and real threshold calibration

- **Goal and description:** Duplicate detection and real threshold calibration; the specific result is in the outputs and acceptance below.
- **Priority / Status / Owner:** P0 / `TODO` / Data Engineering.
- **Dependencies:** DE-T-030, DE-T-021, DE-T-063.
- **Inputs:** Independent real pairs for calibration from accepted sources; a pinned candidate config.
- **Outputs:** An exact/n-gram/vector engine, versioned calibration, and threshold evidence.
- **Steps:** normalize/exact then n-gram/cosine; label pairs near the threshold; measure recall; do not use Test Sets as build data or generate pairs.
- **Acceptance:** ≥95% recall in the labeled sample before the final threshold; until then >=0.90 is temporary and blocks the build; record the boundary case; no final acceptance built on a heuristic only.
- **Verification:** A labeled pair review/recall report and exact/near tests; re-calibration when the model/normalization changes.
- **Requirements:** DE-FR-006, DE-NFR-009.
- **Source / Design:** 31; B/DE near-duplicate; design §6,7,8.
- **Blocking condition / Approval:** The absence of genuine pairs blocks the final calibration; no dependence on final model approval or DE-T-061/080; production use after threshold evidence.

#### DE-T-040 — Preparing and freezing test_open

- **Goal and description:** Preparing and freezing test_open; the specific result is in the outputs and acceptance below.
- **Priority / Status / Owner:** P1 / `TODO` / Data Engineering.
- **Dependencies:** DE-T-021, DE-T-030, DE-T-031, DE-T-032.
- **Inputs:** Accepted open sources, the label guide, and the claim/fact-check rules.
- **Outputs:** A read-only test_open version, manifest/hashes, and counts/limitations.
- **Steps:** Reserve partitions; label and redact; prevent weak site labels; exact/near checks; freeze before KB/baseline/prompts.
- **Acceptance:** Minimum 100/target 200 per category or a clear actual shortfall; no artificial filling; every version is immutable and known to the gate.
- **Verification:** hash/count/label review and a leakage report against the other purposes before release.
- **Requirements:** DE-FR-004, DE-FR-007, DE-FR-008, DE-NFR-002, DE-NFR-009.
- **Source / Design:** 31, 34, 41, 42; design §4,6.
- **Blocking condition / Approval:** A data shortage prevents claiming the minimum, and does not prevent delivering a labeled partial; it does not permit contamination.

#### DE-T-041 — Protocol, collection, and freezing of test_egy

- **Goal and description:** Protocol, collection, and freezing of test_egy; the specific result is in the outputs and acceptance below.
- **Priority / Status / Owner:** P0 / `BLOCKED` / DE + DS + UX/UI + the team.
- **Dependencies:** DE-T-021, DE-T-030, DE-T-031, DE-T-032.
- **Inputs:** Approval of TD-DE-02 for the source/consent/scrub/limited retention/ethics/two annotators/disagreement.
- **Outputs:** An approved protocol, then a frozen Egyptian dataset and a manifest/label guide.
- **Steps:** Document the protocol first; no collection before it; execute the approved labeling; claim split and leakage then freeze.
- **Acceptance:** Minimum 100/target 150 per category or an actual limitation; no generation/translation; a real Egyptian version with the approvals and hashes.
- **Verification:** Protocol evidence and counts and a labeling review and disagreement resolution and hash/leakage checks.
- **Requirements:** DE-FR-004, DE-FR-007, DE-FR-008, DE-NFR-002, DE-NFR-009.
- **Source / Design:** 12, 31, 34, 41, 42; TD-DE-02; design §4,6.
- **Blocking condition / Approval:** TD-DE-02 is open; preparing the proposal is allowed, collection is blocked; it does not make test_open blocked.

#### DE-T-042 — Partitions and Test Set isolation gate before every build

- **Goal and description:** Partitions and Test Set isolation gate before every build; the specific result is in the outputs and acceptance below.
- **Priority / Status / Owner:** P0 / `TODO` / DE; Backend 2 integrates the checks in CI.
- **Dependencies:** DE-T-040, DE-T-031, DE-T-032.
- **Inputs:** All the frozen manifests and the lists of reserved purposes and calibration/config; test_egy if available.
- **Outputs:** A mandatory gate runnable by CLI and evidence for every version/build; a CI handoff (the `--manifests-only` mode only).
- **Steps:** Verify the hash/versions of the test; exact/n-gram/embedding comparison; prevent the Test Set/twins from KB/baseline/prompts/reports; record an absent test_egy explicitly; re-check for every build. The CI mode `--manifests-only` is not a replacement for this gate (C-DE-08).
- **Acceptance:** Any overlap or drift or a missing required manifest stops before knowledge embedding/upsert; no test Qdrant path; a later test_egy version forces re-running the gate before its use and a new build; no CLI flag or path bypasses the gate, and CI does not check content overlap (C-DE-08/09).
- **Verification:** Negative tests for every path; inspect artifacts/manifests; Backend 2 read-only/hash CI evidence; not merely a warning.
- **Requirements:** DE-FR-006, DE-FR-007, DE-NFR-002, DE-NFR-004, DE-NFR-009.
- **Source / Design:** 31, 34, 42; Appendix A; design §4,6,7.
- **Blocking condition / Approval:** DE-T-041 is a conditional approval when its version exists/is used, not a hard prerequisite in its absence; no circumvention by ignoring a known version; the final Egyptian evaluation remains blocked.

#### DE-T-050 — PII patterns, normalization cases, and handoff

- **Goal and description:** PII patterns, normalization cases, and handoff; the specific result is in the outputs and acceptance below.
- **Priority / Status / Owner:** P0 / `DONE` (closed 2026-12-22 on the original DE-only Definition of Done: DE-owned artifacts, Python tests, and HANDOFF delivered in PR #96 (merge commit `249aeeef476c91e5de2348eff17a18ac9706a25b`) with DE/Backend/DS CI green, Backend parity 56/56 and 179/179 PII tests, and DS offline compatibility plus 25/25 contract expectations; the Privacy Disposition Register was published in PR #110 (merge commit `53e62fb9c6a8d7f46b9b643f817aa7a45a549e1a`) with final DS approval. Production H-01, Runtime Integration, and External Processing acceptance remain outside this task under DS/Backend ownership) / DE artifacts; Backend 1 implementation; Backend 2 parity CI; DS external gate.
- **Dependencies:** DE-T-000.
- **Inputs:** Decisions 19/21/32 and H-01 with all PII categories and source handling.
- **Outputs:** patterns/version, input -> expected, FP/FN, and the handoff; the shared `patterns.json` and `cases.json` files (the path is provisional until TD-AI-02) with the specified shape and rules (C-DE-01..07; B1: REQ-DE-01..04, Spec §12.1); the CLI contract per BD-91 (Master Spec v1.2.2 §3.9, verified 2026-12-19): `pii-cases --json [--patterns PATH] [--cases PATH]`, stdout JSON `{patternsVersion,total,passed,failed,results:[{id,actual,pass}]}` in `cases.json` order, stderr diagnostics without input/output text, exit codes 0/1/2.
- **Steps:** Cover email/phones/IDs/accounts/cards/addresses/tokens/passwords/sessions; remove all phones; Arabic-Indic/diacritics/tatweel; a common regex; safe cases, not real PII. Follow the B1 rules (status `B1_PROPOSED_PENDING_TEAM_REVIEW`): no `flags` field (only an embedded `(?i)`); three normalization steps in order (`digits_to_ascii`, `strip_diacritics`, `strip_tatweel`) for detection only, with the replacement applied to the original text through a mandatory offset map in v1; alef unification inside the regex (`[اأإآ]`); a fixed placeholder list with one placeholder per pattern, no numbering and no mapping; the regex must give the same result on .NET (`NonBacktracking`) and Python `re`; mandatory ReDoS tests. Per Master Spec v1.2.2 §3.9 (verified 2026-12-19): merge overlapping matches per BD-90 (start ascending, length descending, pattern-file order; transitive merge of intersecting spans, adjacent spans separate; first match's placeholder; span bounds on the original text); reject any pattern matching an empty string at load and raise `ScrubFailedException` on a runtime zero-length match (BD-93); `digits_to_ascii` covers ASCII/Arabic-Indic/Persian only, with Devanagari recorded as a known-gap false-negative case (BD-92).
- **Acceptance:** Python cases are sound, and the patterns/cases are delivered with a version to Backend 1/2 and DS; no variable-length lookbehind/special flags or recoverable mapping; live parity and AI enforcement are external evidence accepted in DE-T-110, and completeness is not claimed here. The narrower B1 rules prevail where they differ (no lookahead/lookbehind of any kind, and none of the other features forbidden for `NonBacktracking`; logged in design §18.4). `cases.json` covers ASCII, Arabic-Indic, and Persian digits (BD-92) with Hindi/Devanagari digits as a known false-negative gap case, emoji, unusual spaces, scammer and victim numbers (all phones are redacted in v1), known false-negative cases, and diacritics/tatweel inside numbers (to test the offset map), with safe/reserved test values only. Any pattern change bumps `version`; the `pii-cases --json` command prints the Python results with no network and no keys, with exit codes per BD-91 (`0` all passed, `1` any failure with the full JSON printed, `2` usage/file/JSON/schema error with empty stdout).
- **Verification:** Python case results, the cases/version files, and an inspectable handoff state; Backend CI parity (a literal comparison of .NET and Python on `cases.json`) and DS fail-closed proof are verified in DE-T-110.
- **Requirements:** DE-FR-009, DE-FR-010, DE-FR-023, DE-NFR-003, DE-NFR-005.
- **Source / Design:** 19, 21, 32; H-01/TD-SP-01; B1: BD-90..93 (Master Spec v1.2.2 §3.9, verified 2026-12-19); design §8,13.
- **Blocking condition / Approval:** DONE for this task concerns artifacts/Python tests/handoff only; it does not mean parity or AI enforcement is complete. Any absence of external evidence remains BLOCKED in the DE-T-110 subset; it does not block preparing the independent transforms.

#### DE-T-060 — Qdrant payload validator

- **Goal and description:** Qdrant payload validator; the specific result is in the outputs and acceptance below.
- **Priority / Status / Owner:** P1 / `TODO` / Data Engineering; DS consumer.
- **Dependencies:** DE-T-000.
- **Inputs:** Decision 29 and the nine fields and the sourceType values; a reviewed local types contract.
- **Outputs:** A validator and safe fixtures for every sourceType; `payload-schema.json` owned by DE with explicit types: all fields are strings, `url` = `string | null`, `category` is an enum, and `ingestedAt` = ISO 8601 UTC. `evidenceId` = the point ID (a UUID string), internal to `rasid-ai` (the list of allowed citations) and not shown in `sources[]`. Proposed for points other than reports: `UUIDv5(RasidKbNamespace, sourceId + ":" + recordId)` (C-DE-14; `B1_PROPOSED_PENDING_TEAM_REVIEW`).
- **Steps:** Verify the fields and URL null for the two types and the generic UserReports title and ThreatFeed public page; no URL fetching; keep unknown wire constraints as questions.
- **Acceptance:** An invalid payload prevents upsert; no quoted title or malicious url; no leaked Test Set payload; the category enums are not expanded implicitly.
- **Verification:** Valid/invalid unit cases and a review of the DE/DS contract; runtime is not a precondition for building the validator.
- **Requirements:** DE-FR-011.
- **Source / Design:** 5, 6, 29; design §9.
- **Blocking condition / Approval:** Determining unpublished types/limits/nullability needs the owner's review before integration; the B1 proposal (an agreement among DE/DS/B1 awaiting the approval of the owners, C-2; not a final decision) does not fix a value for `RasidKbNamespace`; no new API fields are imposed.

#### DE-T-063 — Preparing the initial embeddings candidate locally

- **Goal and description:** Preparing the initial embeddings candidate locally; the specific result is in the outputs and acceptance below.
- **Priority / Status / Owner:** P1 / `TODO` / Data Engineering; DS starts in parallel.
- **Dependencies:** DE-T-000.
- **Inputs:** Decision 43; the official model/license/version documentation; available local capacity.
- **Outputs:** A pinned candidate config, initial resource evidence, and a DS handoff.
- **Steps:** Verify BAAI/bge-m3 MIT and the commit; dense/cosine/1024/modelSlug; keep the 4 config fields; prepare a measurement independent of Test Sets/the final model. If `multilingual-e5-small` is chosen (BD-06), `queryPrefix` and `passagePrefix` are added to `embeddings.json` as two optional fields only after a written agreement that they are part of the shared contract (C-DE-13). The model weights are loaded offline from the read-only `rasid-models` volume (`HF_HOME=/models`, `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`) and are not merged into the image; the `ai/scripts/fetch_models` script is DS's; DE verifies only the licence and the commit (C-DE-12; B1: BD-88, REQ-DE-23).
- **Acceptance:** No dependency on DE-T-040/061/080 or the final VPS; no production alias switch; the candidate is not final approval; no unapproved external embedding.
- **Verification:** Model commit/license/config validation and a documented local CPU/RAM measurement; no guessed package versions.
- **Requirements:** DE-FR-012, DE-FR-014, DE-NFR-007.
- **Source / Design:** 7, 33, 35, 43; TD-AI-01/02; design §9.
- **Blocking condition / Approval:** A missing licence/commit blocks the run; only the shared mount waits for TD-AI-02; the licence here is NOT_VERIFIED until inspected.

#### DE-T-070 — Python functions, CLI, and Prefect wrapper

- **Goal and description:** Python functions, CLI, and Prefect wrapper; the specific result is in the outputs and acceptance below.
- **Priority / Status / Owner:** P1 / `TODO` / Data Engineering.
- **Dependencies:** DE-T-000.
- **Inputs:** Decision 40 and the conventions when a repository exists; the exact Prefect verification.
- **Outputs:** CLI/task/flow interfaces, safe structured logging, and wrapper tests.
- **Steps:** Separate the business logic; pin verified dependencies; call the same functions from the CLI/flow; make the gates non-bypassable in the wrappers. Execution order only: a standalone CLI first, then the Prefect wrapper; AD-40 is unchanged; the CLI itself produces run logs/evidence (DE-NFR-006). The specified command names: `verify-manifests` (`--manifests-only` and `verify-data`), `pii-cases --json`, and a backfill command with `--from/--to`. Measure Prefect and PostgreSQL memory on the VPS before adoption (C-DE-40; B1: REQ-DE-26).
- **Acceptance:** An independent CLI; the Prefect wrapper only; no hidden defaults for retry/schedule/watermark (the B1 initial values are recorded as configuration values pending team review, not as hidden defaults); metadata only, no application data; the CLI itself produces run logs/evidence.
- **Verification:** Unit/CLI/flow smoke when the implementation is available; outputs/errors version evidence.
- **Requirements:** DE-FR-015, DE-FR-016, DE-FR-025, DE-NFR-005, DE-NFR-006.
- **Source / Design:** 14, 34, 40; design §10,14.
- **Blocking condition / Approval:** Preparing interfaces/functions does not wait for the final model; deploying containers requires TD-AI-02 in DE-T-071.

#### DE-T-071 — Dockerfiles, PostgreSQL metadata, and Qdrant handoff

- **Goal and description:** Dockerfiles, PostgreSQL metadata, and Qdrant handoff; the specific result is in the outputs and acceptance below.
- **Priority / Status / Owner:** P1 / `TODO` / DE its services; Backend 2 root integration/CI.
- **Dependencies:** DE-T-010, DE-T-070.
- **Inputs:** An approved layout; verified images/versions; non-secret network/env.
- **Outputs:** Dockerfiles/config for the DE services, the pg_trgm init, and the mount/service handoff. Deliverables (C-DE-36): the Dockerfiles/config of `rasid-pipelines`; `rasid-pipelines-db` (`postgres:16` + an init for `pg_trgm`); the Qdrant setup with a pinned version + a healthcheck; and `rasid-kb-init`; non-root where possible (`user: postgres` with the volume permissions, mindful of WSL2); the `pg_trgm` script runs on an empty data dir only (B1: REQ-DE-22).
- **Steps:** Verify PG16; pg_trgm; metadata-only; Qdrant service permissions; hand Backend 2 the root Compose/env/CI; do not modify them. Follow the B1 values for the profiles (`core` · `ai` · `pipelines`, with `pipelines` needing `ai`: `docker compose --profile ai --profile pipelines up`) (C-DE-37; B1: BD-04), the separate networks and `rasid-pipelines` without general egress (it reaches only `rasid-api:8080`, `rasid-db:1433`, `rasid-qdrant`, and `rasid-pipelines-db`; sources are downloaded in a separate CLI step outside the persistent container) (C-DE-38; B1: BD-86, REQ-DE-25), and the environment names (C-DE-39; B1: REQ-DE-23, Spec §14).
- **Acceptance:** Build/run evidence for the services; the extension verified from CI; config/Test Set read-only; no app data in PG; network evidence from Backend 2 for the egress limits.
- **Verification:** Container build/health and a pg_trgm query by the owner and mount/permission evidence.
- **Requirements:** DE-FR-015, DE-NFR-004.
- **Source / Design:** 6, 10, 26, 33, 34, 40; TD-AI-02; design §2,10,16.
- **Blocking condition / Approval:** DE-T-010 is BLOCKED; integration does not start before the decision; no default secrets or invented image minor.

#### DE-T-072 — Dedicated DE CI and path-scoped Backend CI

- **Goal and description:** A dedicated Data Engineering CI workflow for the DE Python tests and PII contract cases, and path-scoped Backend CI so unrelated DE-only changes do not run the .NET build/test jobs while the required checks stay present.
- **Priority / Status / Owner:** P1 / `DONE` (2026-12-20: implemented, verified, and delivered in PR #89, merged as `a3a0b43dceac4f103d02f876f43197e97e91a906`; `de-pii-tests`, `backend-build-test`, and `secret-scan` all succeeded on `main`) / Data Engineering; Backend 2 owns the root CI configuration per C-DE-12, edited here only on the owner's explicit instruction.
- **Dependencies:** DE-T-000.
- **Inputs:** The DE test suite and `pii-cases` CLI; the existing `.github/workflows/backend-ci.yml`; the required-check implications of branch protection.
- **Outputs:** `.github/workflows/de-ci.yml` (job `de-pii-tests`: Python 3.11, the 186 unit tests, the 40 PII cases, compileall, step-level path detection, no workflow-level `paths`); an updated `backend-ci.yml` keeping the exact job names `backend-build-test` and `secret-scan`, with step-level changed-file detection and unchanged `secret-scan` behavior.
- **Steps:** Trigger on `pull_request`/`push` to `main` without workflow-level paths filters; detect changed files inside the job with `git diff --name-only "$BASE_SHA...$HEAD_SHA"`; on `push` run all checks unconditionally; on `pull_request` run the DE checks for `data-engineering/**` or `de-ci.yml` and the Backend .NET steps for `backend/**` or `backend-ci.yml`; keep the check jobs always running so a required check never stays Pending.
- **Acceptance:** A DE-only PR runs the DE tests and skips the .NET steps; a Backend-only PR runs .NET and skips DE; a mixed PR runs both; `de-pii-tests`, `backend-build-test`, and `secret-scan` always report; no required check name is renamed; no third-party Python dependency is installed for DE.
- **Verification:** A local Python 3.11 run of all 186 unit tests, the 40 PII cases, and compileall; a YAML parse of both workflow files; a path-detection simulation; final GitHub Actions evidence in the PR.
- **Requirements:** DE-FR-016, DE-NFR-005, DE-NFR-006.
- **Source / Design:** 40; C-DE-12/40; design §7, §8.2.
- **Blocking condition / Approval:** Root CI is Backend 2's per C-DE-12; this edit is authorized by the owner's explicit instruction on 2026-12-20. Branch-protection changes (making `de-pii-tests` required) are owner-side and not made here; CI delivery evidence comes from the PR run.

#### DE-T-062 — Preparing the candidate collection before ingestion

- **Goal and description:** Preparing the candidate collection before ingestion; the specific result is in the outputs and acceptance below.
- **Priority / Status / Owner:** P1 / `TODO` / DE Qdrant; DS read contract.
- **Dependencies:** DE-T-060, DE-T-063, DE-T-071.
- **Inputs:** A pinned service/config/model, the payload validator, and an approved environment namespace.
- **Outputs:** An empty candidate collection and dimension/access validation; a DS read contract ready for verification after the KB is built in DE-T-080; `rasid-kb-init` merged into this task (C-DE-11).
- **Steps:** Create `claims_v1_<modelSlug>` per the config; verify writer/reader permissions; prevent entering datasets here before the gate; leave the KB upsert to DE-T-080. Implement `rasid-kb-init` (one-shot, profile `ai`): it creates the collection and the `claims_current` alias only when absent, on an empty candidate collection free of test data and labeled "non-production candidate"; it is idempotent and NEVER moves an existing alias; `rasid-ai` waits for it (`service_completed_successfully`); every production promotion remains DE-T-064 (B1: BD-87, REQ-DE-22/27; `B1_PROPOSED_PENDING_TEAM_REVIEW`; open to objection through A/12).
- **Acceptance:** No final-approval prerequisite; no test data in Qdrant; collection dimensions and permissions proven and the startup-mismatch contract prepared, without requiring an alias or a live DS read to close this task; re-running `rasid-kb-init` does not change an existing alias. Apart from the create-only local alias of `rasid-kb-init` (a non-production candidate; logged in design §18.4), no active shared alias is created here.
- **Verification:** Inspect the collection schema/dimensions and the service permissions setup and the config; the live DS startup/health verification and the local alias is part of DE-T-080 after the KB, not a prerequisite here; the idempotency of `rasid-kb-init` on restart.
- **Requirements:** DE-FR-012, DE-FR-013, DE-NFR-001, DE-NFR-004.
- **Source / Design:** 6, 7, 33, 35, 43; design §9.
- **Blocking condition / Approval:** Needs a runtime, not the final model; no active shared alias here; the same slug/revision ambiguity before a similar rebuild.

#### DE-T-080 — Building a rebuildable Knowledge Base

- **Goal and description:** Building a rebuildable Knowledge Base; the specific result is in the outputs and acceptance below.
- **Priority / Status / Owner:** P1 / `TODO` / Data Engineering.
- **Dependencies:** DE-T-021, DE-T-030, DE-T-031, DE-T-042, DE-T-060, DE-T-062, DE-T-070.
- **Inputs:** An accepted KB partition, frozen test manifests, a pinned config/model, and a candidate collection.
- **Outputs:** KB version/manifest/hashes, validation, and candidate upsert evidence; conditional local alias initialization and a DS read/health handoff evidence when the candidate environment is integrated.
- **Steps:** Execute FLOW A; the gate before knowledge embedding; record source/pattern/config; an agreed idempotent record identity; compare counts/payload/vector; after validation and the initial measurement, initialize the local claims_current if needed in the separate candidate environment and record DS startup/health; no production promotion.
- **Acceptance:** No Test Set or twin in Qdrant; a rerun does not duplicate; a failure keeps the alias; the same artifacts/config are rebuilt; unknown IDs are settled before upsert.
- **Verification:** A leakage-negative test then build validation/replay and count/hash checks; verify DS startup dimension/health/read after initializing the local candidate alias, without requiring final model approval.
- **Requirements:** DE-FR-003, DE-FR-006, DE-FR-011, DE-FR-012, DE-FR-013, DE-NFR-001, DE-NFR-009.
- **Source / Design:** 6, 12, 14, 29, 31, 33, 34, 40, 41; design §4,6,9,10.
- **Blocking condition / Approval:** A missing source/calibration/manifest blocks the build; the final VPS does not block a local candidate build; the local alias gate is documented in §9.

#### DE-T-061 — Candidate evaluation and the final model decision

- **Goal and description:** Candidate evaluation and the final model decision; the specific result is in the outputs and acceptance below.
- **Priority / Status / Owner:** P1 / `TODO` / DE decides; DS measures retrieval; the team capacity.
- **Dependencies:** DE-T-063, DE-T-080.
- **Inputs:** A candidate KB free of the test; real pairs and an allowed Egyptian sample; capacity evidence.
- **Outputs:** A comparison report for retrieval/resources/licence and a DE decision with limitations.
- **Steps:** Compare bge-m3/e5-large/Qwen3-Embedding-0.6B; optional e5-small; about 100 then 200 if the difference is < about 10; do not index a Test Set; no synthetic sample.
- **Acceptance:** commit/licence/CPU/RAM/retrieval documented; a tie within noise is settled by operation; final approval needs TD-AI-01; measurement and preparation do not wait for it.
- **Verification:** A DS report with dataset/testSet versions and counts; a review of the DE decision and the environment capacity.
- **Requirements:** DE-FR-014, DE-NFR-007, DE-NFR-010.
- **Source / Design:** 7, 8, 35, 42, 43; TD-AI-01; design §9.
- **Blocking condition / Approval:** The absence of a sample/measurement/capacity blocks the final decision only; TD-DE-02 governs any new Egyptian collection.

#### DE-T-064 — Model promotion and production alias after approval

- **Goal and description:** Model promotion and production alias after approval; the specific result is in the outputs and acceptance below.
- **Priority / Status / Owner:** P1 / `TODO` / Data Engineering; DS read compatibility; the team capacity.
- **Dependencies:** DE-T-061, DE-T-080.
- **Inputs:** A final decision and capacity; candidate validation and dataset/model config versions.
- **Outputs:** Alias change evidence and a rollback/restore compatibility record.
- **Steps:** Create a new collection when the model changes; re-ingest after the gate; verify vectors/payload/count/retrieval; switch claims_current by pipelines only.
- **Acceptance:** No alias switch on partial failure; no candidate in production without final evidence; DS startup/health matches; unresolved same-slug naming blocks that switch.
- **Verification:** Before/after alias/config checks and read compatibility and rebuild evidence; no assumption of an unverified atomic command syntax.
- **Requirements:** DE-FR-012, DE-FR-013, DE-FR-014, DE-NFR-007, DE-NFR-008, DE-NFR-010.
- **Source / Design:** 6, 7, 8, 33, 43; TD-AI-01/02; design §9,17.
- **Blocking condition / Approval:** Settle the model/capacity before promotion; this does not block DE-T-063 or DE-T-062.

#### DE-T-081 — Delivery of baseline data and prompt examples

- **Goal and description:** Delivery of baseline data and prompt examples; the specific result is in the outputs and acceptance below.
- **Priority / Status / Owner:** P1 / `TODO` / DE data; DS training/prompts/evaluation.
- **Dependencies:** DE-T-021, DE-T-030, DE-T-031, DE-T-042.
- **Inputs:** Accepted sources, test-free partition versions, and DS needs.
- **Outputs:** Baseline/prompt data manifests, a label guide/source/licence, and leakage evidence.
- **Steps:** Execute the gates for every build; AFND source split and baseline only; no artificial balance; hand DS the versions/counts and the data defects; record an acknowledgment/objection if received.
- **Acceptance:** No Test Set/near duplicate in any artifact or example; DS owns class weights/training; TD-DE-04 is not blocking; a production baseline verdict needs TD-DS-02.
- **Verification:** Artifact/hash/partition inspection and a handoff review; no classifier or prompt execution by DE.
- **Requirements:** DE-FR-003, DE-FR-006, DE-FR-008, DE-NFR-009.
- **Source / Design:** 12, 14, 31, 34, 39, 41, 42; TD-DE-04; TD-DS-02; design §4,6,15.
- **Blocking condition / Approval:** Only source/leakage obstacles; no final Qdrant/model dependency for the handoff except the pinned duplicate-comparison model.

#### DE-T-090 — Report ingestion after H-04 approval

- **Goal and description:** Report ingestion after H-04 approval; the specific result is in the outputs and acceptance below.
- **Priority / Status / Owner:** P0 / `BLOCKED` / DE pipeline; Backend 1 API/lifecycle.
- **Dependencies:** DE-T-001, DE-T-050, DE-T-031, DE-T-042, DE-T-060, DE-T-064, DE-T-070.
- **Inputs:** TD-DE-01/H-04 approved and the GET/outcome/auth/network contract and namespace/limit/race resolved; the B1 values recorded as pending inputs (C-DE-16..25; `B1_PROPOSED_PENDING_TEAM_REVIEW`).
- **Outputs:** A report flow and contract/idempotency/retention handoff evidence.
- **Steps:** GET the three fields; second scrub/quality/leakage; UUIDv5/reportId; a stable version; upsert then outcome; test retry/conflict and deletion with the owner's handling. Per the B1 values: call `GET /internal/reports/accepted?limit=` with `X-Service-Key` (a `401` stops and reports, no retry), FIFO, and repeat until empty under a per-cycle iteration cap set in the configuration (initially every 15 minutes; `limit` default 100, maximum 500); `upsert` with `UUIDv5(RasidReportNamespace, reportId)` (the namespace value is fixed by DE at implementation and documented in design.md); on a retry read `payload.datasetVersion` from the existing Qdrant point and reuse it; the write order is staging before outcome, commit after `204`, and delete both on `404`; a permanent rejection (scrub/leakage/quality) is `Discarded` and a transient failure sends no outcome; a retry after a successful `upsert` and a failed `outcome` repeats the `upsert` with the same point ID then the `outcome` with doubling backoff (the numbers are initial configuration values; B1 gave none); logs carry `reportId` and the result only.
- **Acceptance:** Baseline 27 is separate; H-04 requires the Ingested version only; same version 204/different conflict; no original image/raw report/SQL Reports; no ingest after a failed eligibility. Outcome mapping: `Ingested` with a valid `datasetVersion` → `204`; the same version again → `204` with no change; a different version → `409` (stop and report); an invalid `datasetVersion` → `400` (stop and report); `Discarded` → `204` (also for a deleted report); `Ingested` and the report not found → `404` (delete the Qdrant point and the staging copy and log without text) (B1: Master Spec §8.3, REQ-DE-09..11).
- **Verification:** Mock/published contract tests then integration with authorization; Backend lifecycle evidence for account deletion and identity; failures without PII.
- **Requirements:** DE-FR-006, DE-FR-010, DE-FR-011, DE-FR-017, DE-FR-018, DE-FR-027, DE-NFR-001, DE-NFR-003, DE-NFR-009.
- **Source / Design:** 17, 19, 20, 24, 25, 27, 28, 29, 31, 33; H-04/TD-DE-01; design §4,11,13.
- **Blocking condition / Approval:** No ingestion run until H-04 and the deletion-race contract; preparing fixtures/reviewing the contract is allowed; production uses DE-T-064. H-04 remains `RECOMMENDED_PENDING_TEAM_APPROVAL`: specified by B1, activation after team approval (X-12) and publication of the contract.

#### DE-T-100 — UTC aggregator and the shorteners list

- **Goal and description:** UTC aggregator and the shorteners list; the specific result is in the outputs and acceptance below.
- **Priority / Status / Owner:** P1 / `TODO` / DE aggregate; Backend 1 schema and Backend 2 fact/API.
- **Dependencies:** DE-T-011, DE-T-070.
- **Inputs:** Schema/migrations/limited account; versioned shortener evidence; Decisions 23/30; the DDL of `ScanTrendFacts` and the two aggregate tables (C-DE-27/28).
- **Outputs:** Aggregator functions/transaction, the list, and counts reconciliation.
- **Steps:** Read day/category/verdict/domain only; category for every Completed; domains S/D only/ignore null; exclude shorteners; a DELETE+INSERT transaction per day. Per the B1 values (`B1_PROPOSED_PENDING_TEAM_REVIEW`): one transaction per day covers both tables (DELETE both then INSERT both; a failure rolls back both) on a `READ_COMMITTED_SNAPSHOT` DB (C-DE-30); rebuild the last two UTC days every 15 minutes, do not start before `rasid-api` is healthy, a one-time backfill `--from/--to` for older days, and no deletion of older days (C-DE-31); the `shorteners.vN` list is owned by DE, its version is recorded in every run, any version change triggers a backfill of the whole window, and the exclusion happens at aggregation time only (C-DE-32); the aggregation rules are `GROUP BY Day, Category` with a `NULL` row for the unclassified, and domains with `Verdict IN ('Suspicious','Dangerous')`, `Domain IS NOT NULL`, and not in the shorteners list (compared after `lower()`) (C-DE-29); our reconciliation is against `ScanTrendFacts` directly (`COUNT` per day) (C-DE-34).
- **Acceptance:** No fact modification/adding a status; Backend's primary domain is authoritative; no daily k suppression; no IDs; null category per the published H-07 only; replay/rollback are correct.
- **Verification:** Fixtures for correctness/reconciliation/rollback and permission evidence; verify the shortener source/version, with no automatic approval of a proposed list.
- **Requirements:** DE-FR-019, DE-FR-020, DE-FR-021, DE-NFR-001.
- **Source / Design:** 23, 30; TD-X-01; H-03/H-07; design §12.
- **Blocking condition / Approval:** The runtime needs DE-T-011; production needs H-03/TD-BE-02 and H-07/TD-DS-01 and k; preparing pure functions does not stop on these approvals. The `Category = NULL` row and the affected production run stay behind H-07 (still pending).

#### DE-T-101 — Hidden-row ratio measurement and delivery of the k decision

- **Goal and description:** Hidden-row ratio measurement and delivery of the k decision; the specific result is in the outputs and acceptance below.
- **Priority / Status / Owner:** P2 / `TODO` / DE measurement; Backend 2 suppression/a joint decision.
- **Dependencies:** DE-T-100.
- **Inputs:** Real aggregate observations for the period; unapproved k candidates.
- **Outputs:** A report of counts/hidden ratio/denominator/window and a recommendation to the owners.
- **Steps:** Compare the options with the definition of the denominator and the period; review privacy/utility; hand over to Backend 2; request period-filter evidence after the decision. Report the ratio of hidden domains at k=3, k=5, and k=10 over periods of 7, 30, and 90 days (default 30), on real data only (C-DE-33; B1: REQ-DE-20, BD-55).
- **Acceptance:** No waiting for approval to start the measurement; 5/min3 remain proposals; Backend 2 alone filters topDomains on the period total; document the final approval or BLOCKED for the fixation. Backend initially sets `RASID_TRENDS_MIN_K=5` and refuses to run below 3 (a B1 initial value); TD-DE-03 remains `RECOMMENDED_PENDING_TEAM_APPROVAL`.
- **Verification:** A review of the calculations on real data and Backend API tests after k is approved.
- **Requirements:** DE-FR-022.
- **Source / Design:** 23, 30; TD-DE-03; design §12.
- **Blocking condition / Approval:** The absence of real observations blocks an actual measurement; the absence of a k decision blocks the fixation only, and does not turn the task into a circular approval prerequisite.

#### DE-T-110 — Verifying contract, security, and boundary integration

- **Goal and description:** Verifying contract, security, and boundary integration; the specific result is in the outputs and acceptance below.
- **Priority / Status / Owner:** P0 / `TODO` / DE its evidence; Backend 1/2 and DS enforcement evidence.
- **Dependencies:** DE-T-080, DE-T-081, DE-T-100.
- **Inputs:** DE artifacts; Backend permission/CI/contract evidence; DS scrub/SSRF/startup; approvals for the affected paths; Backend 2 evidence for the networks (the `rasid-pipelines` egress limits), the idempotency of `rasid-kb-init`, the offline models, and the CI commands (`verify-manifests --manifests-only`, `pii-cases --json`).
- **Outputs:** Suite results and PASS/FAIL/BLOCKED states with the owner and version.
- **Steps:** Review source/leakage/payload/vector/SQL/regex; obtain H-01 fail-closed and H-05 transport/outbound; local OCR/exception; test nullable/k/Reports only after the gate.
- **Acceptance:** A DE suite does not mean AI/Backend implementation; no skipped=PASS; no forbidden SQL; no PII logs; no external OCR without a separate consent/retention/threat approval.
- **Verification:** DE tests + owner-supplied evidence/version/date; inspect safe traces; the report branch after DE-T-090, test_egy after DE-T-041, the final alias after DE-T-064.
- **Requirements:** DE-FR-005, DE-FR-009, DE-FR-012, DE-FR-013, DE-FR-015, DE-FR-019, DE-FR-020, DE-FR-021, DE-FR-022, DE-FR-023, DE-FR-024, DE-FR-026, DE-FR-027, DE-NFR-003, DE-NFR-004, DE-NFR-006.
- **Source / Design:** 5, 6, 19, 21, 23, 24, 25, 27, 29, 30, 31, 32, 33, 40; H-01/H-05/H-06/H-07; TD-DS-03/SP-03; design §7,8,9,11,12,13,14.
- **Blocking condition / Approval:** Every subset is independent: no run of a pending contract; the unavailability of evidence keeps that part BLOCKED and a full suite success is not claimed.

#### DE-T-111 — Verifying recovery and rebuild

- **Goal and description:** Verifying recovery and rebuild; the specific result is in the outputs and acceptance below.
- **Priority / Status / Owner:** P2 / `TODO` / DE; the integration owners for the external failures.
- **Dependencies:** DE-T-080, DE-T-100, DE-T-070.
- **Inputs:** Versioned source/config/backup and test services; the report branch after its approval.
- **Outputs:** Recovery/replay/restore evidence and operating limits.
- **Steps:** Test invalid source/scrub/leakage/vector; Qdrant/PG outages; SQL rollback; recover the dataset/hash then rebuild; the report retry after DE-T-090 only. Add the `404` report race (a `404` on `Ingested` deletes the point and the staging copy and logs without text; after DE-T-090 only) and restarting `rasid-kb-init` (it does not move an existing alias).
- **Acceptance:** A failure does not switch the alias or publish a partial output; restore matches; no invented retry/SLA/RPO/RTO; no saving of raw failed content; restarting `rasid-kb-init` does not change an existing alias.
- **Verification:** Safe fault-injection in a test env; hashes/counts/status checks and logs; the owner's evidence in the outages outside the scope.
- **Requirements:** DE-FR-025, DE-NFR-001, DE-NFR-002, DE-NFR-006, DE-NFR-008.
- **Source / Design:** 23, 30, 31, 34, 40; H-04 conditional; design §10,14,17.
- **Blocking condition / Approval:** No services or backup implementation in the workspace; the report states the reality and does not equate design with proof.

#### DE-T-120 — Full operational acceptance and evidence delivery

- **Goal and description:** Full operational acceptance and evidence delivery; the specific result is in the outputs and acceptance below.
- **Priority / Status / Owner:** P2 / `TODO` / DE; the external owners approve their outputs.
- **Dependencies:** DE-T-041, DE-T-064, DE-T-081, DE-T-090, DE-T-101, DE-T-110, DE-T-111.
- **Inputs:** All artifacts/approvals/evidence; TD-RF-01 privacy disclosure and source unchanged checks.
- **Outputs:** Acceptance of a complete path or a partial handoff with explicit gates inside the four documents.
- **Steps:** Review counts/hashes/permissions/retrieval/rebuild/backups/consent/CI; record TD-DE-04 acknowledgment if available without blocking; review the source decisions without modification.
- **Acceptance:** DONE for the full operation only after the requirements of the paths; the absence of Egypt/Reports means a partial handoff, not completion of the path; no final deployment or automatic commit.
- **Verification:** A review of the FR/NFR acceptance and owner evidence and source hashes; an explicit limitations report.
- **Requirements:** DE-FR-004, DE-FR-025, DE-NFR-006, DE-NFR-007, DE-NFR-008, DE-NFR-010.
- **Source / Design:** 9, 14, 31, 34, 40, 43; TD-RF-01/DE-04; A/12; design §15,17,18,19.
- **Blocking condition / Approval:** H-04 and TD-DE-02 and capacity/layout/k/H-07/external evidence may block the full operation; they do not block the completion of the documentation.

## 4. Dependencies Diagram and Gates

The hard arrows are the Dependencies in the cards only. The dashed ones are approvals/conditional subsets and do not create a global prerequisite. Gate rejection states block the path even if the preparation task has finished.

```mermaid
flowchart TD
  T000["DE-T-000"]
  T001["DE-T-001"]
  T010["DE-T-010"]
  T011["DE-T-011"]
  T020["DE-T-020"]
  T021["DE-T-021"]
  T030["DE-T-030"]
  T031["DE-T-031"]
  T032["DE-T-032"]
  T040["DE-T-040"]
  T041["DE-T-041"]
  T042["DE-T-042"]
  T050["DE-T-050"]
  T060["DE-T-060"]
  T063["DE-T-063"]
  T070["DE-T-070"]
  T071["DE-T-071"]
  T072["DE-T-072"]
  T062["DE-T-062"]
  T080["DE-T-080"]
  T061["DE-T-061"]
  T064["DE-T-064"]
  T081["DE-T-081"]
  T090["DE-T-090"]
  T100["DE-T-100"]
  T101["DE-T-101"]
  T110["DE-T-110"]
  T111["DE-T-111"]
  T120["DE-T-120"]
  T000 --> T001
  T000 --> T010
  T000 --> T011
  T000 --> T020
  T020 --> T021
  T020 --> T030
  T050 --> T030
  T000 --> T031
  T030 --> T032
  T021 --> T032
  T063 --> T032
  T021 --> T040
  T030 --> T040
  T031 --> T040
  T032 --> T040
  T021 --> T041
  T030 --> T041
  T031 --> T041
  T032 --> T041
  T040 --> T042
  T031 --> T042
  T032 --> T042
  T000 --> T050
  T000 --> T060
  T000 --> T063
  T000 --> T070
  T000 --> T072
  T010 --> T071
  T070 --> T071
  T060 --> T062
  T063 --> T062
  T071 --> T062
  T021 --> T080
  T030 --> T080
  T031 --> T080
  T042 --> T080
  T060 --> T080
  T062 --> T080
  T070 --> T080
  T063 --> T061
  T080 --> T061
  T061 --> T064
  T080 --> T064
  T021 --> T081
  T030 --> T081
  T031 --> T081
  T042 --> T081
  T001 --> T090
  T050 --> T090
  T031 --> T090
  T042 --> T090
  T060 --> T090
  T064 --> T090
  T070 --> T090
  T011 --> T100
  T070 --> T100
  T100 --> T101
  T080 --> T110
  T081 --> T110
  T100 --> T110
  T080 --> T111
  T100 --> T111
  T070 --> T111
  T041 --> T120
  T064 --> T120
  T081 --> T120
  T090 --> T120
  T101 --> T120
  T110 --> T120
  T111 --> T120
  G529{"TD-AI-02"}
  G529 -.-> T010
  G531{"SQL migrations/account"}
  G531 -.-> T011
  G533{"TD-DE-02"}
  G533 -.-> T041
  G535{"TD-DE-01/H-04"}
  G535 -.-> T090
  G537{"TD-AI-01 final capacity"}
  G537 -.-> T061
  G537 -.-> T064
  G540{"H-03/H-07 production only"}
  G540 -.-> T100
  G542{"TD-DE-03 fixation only"}
  G542 -.-> T101
  G544{"TD-RF-01 release privacy"}
  G544 -.-> T120
  T041 -.->|when the version exists| T042
  T090 -.->|report subset| T110
  T090 -.->|report recovery subset| T111
  T041 -.->|Egyptian subset| T110
  T064 -.->|final alias subset| T110
```

## 5. External Owners' Deliverables

| Producer | Consumer | Deliverable/acceptance evidence | Status/task |
|---|---|---|---|
| Backend 1 | DE | SQL schema/migrations and Reports lifecycle/internal contracts; no direct Reports | NOT_VERIFIED; DE-T-001, DE-T-011, DE-T-090 |
| Backend 2 | DE/DS | root Compose/env/CI and read-only mounts and SQL/network provisioning and regex/hash parity | TD-AI-02 OPEN_QUESTION; DE-T-010, DE-T-071, DE-T-110 |
| DE | DS | datasets/manifests/Test Sets/label guide/config and the candidate; no classifier training | DE-T-040, DE-T-041, DE-T-063, DE-T-081 |
| DS | DE | retrieval/activeModel/startup/H-01/H-05 evidence and data issues | NOT_VERIFIED; DE-T-061, DE-T-110 |
| DE | Backend 2 then React 2 | aggregates and the shortener version and hidden-row evidence; the period k is implemented by Backend 2 | DE-T-100, DE-T-101 |
| UX/UI and the team | DE | consent/ethics/test_egy protocol and aggregate disclosure | TD-DE-02/TD-RF-01; DE-T-041, DE-T-120 |
| Backend 2 | DE | The profiles (`core`/`ai`/`pipelines`), the separate networks, the wiring of `rasid-models-init`, and the `DOCKER-USER` private-address controls on the VPS (C-DE-37/38; B1: BD-04, BD-86) | `B1_PROPOSED_PENDING_TEAM_REVIEW`; TD-AI-02 OPEN_QUESTION; NOT_VERIFIED; DE-T-010, DE-T-071, DE-T-110 |
| DS | DE | The `ai/scripts/fetch_models` script (the `rasid-models` volume, offline) (C-DE-12; B1: BD-88) | `B1_PROPOSED_PENDING_TEAM_REVIEW`; NOT_VERIFIED; DE-T-063 |
| Backend 1 | DE | The DDL of `ScanTrendFacts` and the two aggregate tables, `READ_COMMITTED_SNAPSHOT` (`db/init/00-rcsi.sql`), and the two internal Reports paths (C-DE-26..28, 30; B1: BD-56..59, Master Spec §8.3) | `B1_PROPOSED_PENDING_TEAM_REVIEW`; NOT_VERIFIED; DE-T-001, DE-T-011, DE-T-090 |

## 6. Requirements-to-Tasks Map

The acceptance, source, owner, and design of every requirement are in project §§7–8; every card above repeats the requirement IDs it implements. The table does not claim implementation; all requirements are NOT_VERIFIED in implementation until evidence.

| Requirement | Tasks | Implementation state/gate |
|---|---|---|
| DE-FR-001 | DE-T-020, DE-T-021 | NOT_VERIFIED |
| DE-FR-002 | DE-T-020, DE-T-021, DE-T-030 | NOT_VERIFIED |
| DE-FR-003 | DE-T-080, DE-T-081 | NOT_VERIFIED |
| DE-FR-004 | DE-T-031, DE-T-040, DE-T-041, DE-T-120 | NOT_VERIFIED; TD-DE-02 for the Egyptian branch |
| DE-FR-005 | DE-T-030, DE-T-110 | NOT_VERIFIED |
| DE-FR-006 | DE-T-032, DE-T-042, DE-T-080, DE-T-081, DE-T-090 | NOT_VERIFIED; H-04/the Reports contract |
| DE-FR-007 | DE-T-040, DE-T-041, DE-T-042 | NOT_VERIFIED; TD-DE-02 for the Egyptian branch |
| DE-FR-008 | DE-T-021, DE-T-040, DE-T-041, DE-T-081 | NOT_VERIFIED; TD-DE-02 for the Egyptian branch |
| DE-FR-009 | DE-T-050, DE-T-110 | NOT_VERIFIED |
| DE-FR-010 | DE-T-050, DE-T-090 | NOT_VERIFIED; H-04/the Reports contract |
| DE-FR-011 | DE-T-060, DE-T-080, DE-T-090 | NOT_VERIFIED; H-04/the Reports contract |
| DE-FR-012 | DE-T-063, DE-T-062, DE-T-064, DE-T-110, DE-T-080 | NOT_VERIFIED; final capacity/measurement |
| DE-FR-013 | DE-T-062, DE-T-064, DE-T-110, DE-T-080 | NOT_VERIFIED; final capacity/measurement |
| DE-FR-014 | DE-T-063, DE-T-061, DE-T-064 | NOT_VERIFIED; final capacity/measurement |
| DE-FR-015 | DE-T-070, DE-T-071, DE-T-110 | NOT_VERIFIED |
| DE-FR-016 | DE-T-030, DE-T-070 | NOT_VERIFIED |
| DE-FR-017 | DE-T-001, DE-T-090 | NOT_VERIFIED; H-04/the Reports contract |
| DE-FR-018 | DE-T-001, DE-T-090 | NOT_VERIFIED; H-04/the Reports contract |
| DE-FR-019 | DE-T-011, DE-T-100, DE-T-110 | NOT_VERIFIED; production H-03/H-07/k |
| DE-FR-020 | DE-T-100, DE-T-110 | NOT_VERIFIED; production H-03/H-07/k |
| DE-FR-021 | DE-T-011, DE-T-100, DE-T-110 | NOT_VERIFIED; production H-03/H-07/k |
| DE-FR-022 | DE-T-101, DE-T-110 | NOT_VERIFIED; production H-03/H-07/k |
| DE-FR-023 | DE-T-050, DE-T-110 | NOT_VERIFIED |
| DE-FR-024 | DE-T-110 | NOT_VERIFIED |
| DE-FR-025 | DE-T-000, DE-T-031, DE-T-070, DE-T-111, DE-T-120 | NOT_VERIFIED |
| DE-FR-026 | DE-T-110 | NOT_VERIFIED |
| DE-FR-027 | DE-T-001, DE-T-090, DE-T-110 | NOT_VERIFIED; H-04/the Reports contract |
| DE-NFR-001 | DE-T-062, DE-T-080, DE-T-090, DE-T-100, DE-T-111 | NOT_VERIFIED; H-04/the Reports contract, production H-03/H-07/k |
| DE-NFR-002 | DE-T-031, DE-T-040, DE-T-041, DE-T-042, DE-T-111 | NOT_VERIFIED; TD-DE-02 for the Egyptian branch |
| DE-NFR-003 | DE-T-050, DE-T-090, DE-T-110 | NOT_VERIFIED; H-04/the Reports contract |
| DE-NFR-004 | DE-T-011, DE-T-042, DE-T-062, DE-T-071, DE-T-110 | NOT_VERIFIED |
| DE-NFR-005 | DE-T-030, DE-T-050, DE-T-070 | NOT_VERIFIED |
| DE-NFR-006 | DE-T-070, DE-T-110, DE-T-111, DE-T-120 | NOT_VERIFIED |
| DE-NFR-007 | DE-T-063, DE-T-061, DE-T-064, DE-T-120 | NOT_VERIFIED; final capacity/measurement |
| DE-NFR-008 | DE-T-031, DE-T-064, DE-T-111, DE-T-120 | NOT_VERIFIED; final capacity/measurement |
| DE-NFR-009 | DE-T-032, DE-T-040, DE-T-041, DE-T-042, DE-T-080, DE-T-081, DE-T-090 | NOT_VERIFIED; H-04/the Reports contract, TD-DE-02 for the Egyptian branch |
| DE-NFR-010 | DE-T-001, DE-T-010, DE-T-061, DE-T-064, DE-T-120 | NOT_VERIFIED; final capacity/measurement |

## 7. Progress Management

The useful next step: handle DE-T-001, DE-T-010, and DE-T-011 with the contract owners when they are available, recording the B1 values as pending inputs (they close open questions but do not promote H-04/H-07; the official approval X-12 is still pending); DE-T-060, DE-T-063, DE-T-070, and DE-T-031 can be prepared independently within DE's ownership after knowing the repository conventions. DE-T-020 is complete: its provisional local Source Registry and acceptance-gate slice is implemented and merged into `main` (PR #133); actual verification of candidates, licences, and evidence remains DE-T-021's responsibility. TD-AI-02 remains open and is neither approved nor completed by this progress. Do not assume that the documentation folder is the implementation repository or that TD-AI-02 is approved. Do not attribute the success of source/CI/SQL/AI to this audit.

The added IDs: DE-T-042 for the preventive leakage gate, DE-T-063 to prepare the candidate without waiting for its approval, DE-T-064 to separate the final promotion, DE-T-081 for the delivery of the redacted baseline/prompt data. No original ID was renumbered.

## 8. Dated Inspection and Verification Evidence

- Date: 2026-11-03; the verified root is H:/azooz/Software Engineering/ALI.
- Before the change: six Markdown files only: the two originals and project/design/AGENTS/task in the root; no implementation subdirectory or config/tests/Docker/SQL/CI or additional hidden files in rg --files --hidden.
- Git is installed but git status returned not a git repository; the Git baseline diff and earlier changes are NOT_VERIFIED, so no clean-tree claim. No commit/push.
- By the authorization of the task prompt, the four documents themselves were moved to data-engineering/; the two sources stayed in the root. No implementation files were created or modified.
- The two originals were read in full including A/B/C/D and C1–C93 and every TD, and the meanings and approval statuses were compared; coverage is in design §18.
- The original SHA-256 of the architecture: `4564837efef4eccf174e61bb752d78ce8daa00c3055c8283afefe4d4ca7f4b93`.
- The original SHA-256 of the register: `f5b487df259236d6d395ed3fb04b2dec9a2aafabef003441148b75a5ea8df872`.
- Documentation verification dated 2026-11-03: PASS. Read-only Python commands checked the inventory and UTF-8/absence of replacement characters and Markdown links and table cell counts and headings and code fences and IDs and cross-references and graph/source hashes; they ended with an empty errors list and exit code 0.
- The results: 27 DE-FR and 10 DE-NFR = 37 unique requirement IDs, 28 unique task IDs, 69 hard dependency edges; zero orphan/missing IDs or mapping mismatches or cycles; the hard arrows in Mermaid match the Dependencies literally. The Mermaid check here is for connectivity and textual structure with a review of the diagrams, and is not a claim of testing an application.
- Source coverage: 43 independent decision rows and 8 H with their individual statuses and 20 TD match the team register identifiers. The source SHA-256 after the modification matches the values above. Four documents only in data-engineering/ and no fifth file or source change.
- The two originals and the four documents were re-audited by an independent read-only reviewer; verdict PASS after correcting the backup/DVC/read-only semantics and the hidden candidate-acceptance cycle and the FR links and the handoff status. No critical or major or minor findings are open in the documentation; the original ambiguity and the approvals are still explicit in design §18.4.
- Card states: DONE=1 (inventory only), BLOCKED=5, TODO=22. The completion of the documentation does not mean the completion of implementation; the full operational acceptance DE-T-120 is still TODO.
- The application and operational tests: not present in the inspected scope; any external implementation is NOT_VERIFIED. DE-T-000 is DONE for the inspection only, and no pipeline is DONE.
- Date: 2026-12-11. The SHA-256 of the architecture and of the register were recomputed (`sha256sum` and Python `hashlib`) and match the values recorded above; the architecture and the register were not modified.
- 2026-12-11: SHA-256 of `Rasid-Backend-Master-Spec.md` and of `Rasid-Backend-Requests-to-DE-and-DS.md`: NOT_VERIFIED (the two files were not provided; no hash was computed or invented). The Backend values recorded in the four documents are transcribed from the change specification only and were not compared with the Backend documents.
- 2026-12-11: The B1 values (`BD`/`CHG`/`X`) recorded in the four documents carry the status `B1_PROPOSED_PENDING_TEAM_REVIEW`; official team approval = X-12, pending. No task status, task ID, or dependency edge was changed by this update.
- 2026-12-11: Verification of the four updated English documents, executed with read-only Python (46 automated checks, all PASS, plus 13 checks of the pre-agreed rules): UTF-8 and absence of replacement characters; balance of code fences; table cell counts in every table; relative Markdown links (resolved by file name); 27 DE-FR and 10 DE-NFR, unique and complete; 28 unique task IDs identical to the original; the Dependencies, the Requirements fields, and the statuses of all 28 cards identical to the original; DONE=1 (DE-T-000), BLOCKED=5 (DE-T-001, DE-T-010, DE-T-011, DE-T-041, DE-T-090), TODO=22; the bidirectional mapping between project §§7–8 (positional columns, so that the DE-T-064 inside the text of DE-FR-012 is not mistaken for a task cell), the Requirements field of every card, and task §6 (37 requirements, no mismatch, no orphan task, every requirement has a task); 69 hard Mermaid edges equal to the Dependencies and no cycles; the 6 Mermaid diagrams of design.md keep their arrow counts; the 28 H/TD rows of design §18.2/§18.3 keep their status tokens identical to the original; no sentence puts the standalone word APPROVED next to a B1 decision (a scan of all four documents found none); every original identifier (DE-T-, DE-FR-, DE-NFR-, DE-R-, TD-, H-, AD-, RASID_ variables, A/ references) is preserved in each document; no untranslated Arabic remains except the product name and regex literals; every one of the 43 change decisions C-DE-01..43 appears in at least one document; exactly four documents in the folder.
- 2026-12-11: Not verified by these checks: the semantic fidelity of the translation (checked by token preservation and by structure, not by a second reader); the rendering of the Mermaid diagrams (checked as text and edges only); the Backend values (see above); the Git state (no repository). The completion of the documentation does not mean the completion of implementation; the full operational acceptance DE-T-120 is still TODO.
- Date: 2026-12-17; official repository re-inspection (read-only) at `D:\Rasid`, branch `main`, HEAD `b0b3e4cc0866d2d3ac0b56a618f165ef0bbccdc3`, clean tracked working tree (`git status --porcelain` empty). The four documents remain local-only through `.git/info/exclude` lines 7–10 (AGENTS `:7`, project `:8`, design `:9`, task `:10`); the only tracked file under `data-engineering/` is `.gitkeep`.
- 2026-12-17: `docs/backend/Rasid-Backend-Master-Spec.md` verified at v1.2.1; SHA-256 raw `d8a28896653caaf750a0be4d45230a3bc759ebef3debfff3c5cbf4aa5f03d4a3`, LF-normalized `f1d97c86a69225d5003b5fed0ed4c4ff5d7c5e631d3e440f54a5a177bb67e4fb`. `Rasid-Backend-Requests-to-DE-and-DS.md` remains absent from the repository (content/version `NOT_VERIFIED`, not reconstructed); `REQ-DE-*` citations except `REQ-DE-02` remain unverifiable.
- 2026-12-17: architecture raw SHA-256 `4564837efef4eccf174e61bb752d78ce8daa00c3055c8283afefe4d4ca7f4b93` matches the value recorded above; register raw SHA-256 `4c2d50b65beebe8c8f0f8630cc92d7cbf94b99b1324fffb2ab598d42a70b152c`, LF-normalized `f5b487df259236d6d395ed3fb04b2dec9a2aafabef003441148b75a5ea8df872` = the value recorded above.
- 2026-12-17: verified against Master Spec v1.2.1 — BD-50..59 (§3.5), BD-65 (§3.6), CHG-03 (§16), BD-06 E5 prefixes (§3), the PII environment variables (§14), and BD-88 model/OCR assets (§3). Applied in this batch: corrected `../docs/...` source paths in all four documents (E-19, E-02, E-06, E-07, E-15 and the DE-T-001 input path); design §1 version/date/status/links (E-03..E-06); design §9.2/§18.5 E5 wording (E-08..E-10); design §16 PII rows (E-11); design §18.5 BD-50..59/BD-65/CHG-03 rows (E-12..E-14) and the BD-88 clarification; design X-02/X-12 and root-CI gate notes; project §3/DE-FR-012 ownership clarifications and §9 PII variables (P-03, P-04); project date (E-01); task §1 date/status (E-16, E-18); AGENTS §1 items 4–7 (E-19). BD/CHG values remain `B1_PROPOSED_PENDING_TEAM_REVIEW`; no approval, task ID, status, priority, or dependency was changed.
- 2026-12-17: backlog re-verification (read-only Python): 28 unique cards; DONE=1 (DE-T-000), BLOCKED=5 (DE-T-001, DE-T-010, DE-T-011, DE-T-041, DE-T-090), TODO=22; 69 hard dependency edges equal to the 69 Mermaid arrows with no unknown IDs; 27 DE-FR + 10 DE-NFR = 37 with complete mapping to task §6; design §18.1 = 43 decision rows, §18.2 = 8 H rows, §18.3 = 20 TD rows; every relative Markdown link in the four documents resolves.
- 2026-12-17: still unresolved and explicitly not changed: the Requests document and the `REQ-DE-*` tags (except `REQ-DE-02`); the four-field embeddings contract vs the AI loader (which reads only `modelSlug`/`vectorSize`) — integration `OPEN_QUESTION`; the Qdrant payload schema and the namespace value (unpublished); the exact scope of X-12 (recorded as an unresolved team-process question); the canonical PII paths/mounts (TD-AI-02); root Compose / root `.env.example` / root CI contents (Backend 2's; the PII parity and manifest gates are not yet implemented in `.github/workflows/backend-ci.yml`); `config/` and `data-platform/` (not present, still TD-AI-02). The historical entries above remain as recorded.
- Date: 2026-12-19; documentation reconciliation audit (read-only) at `D:\Rasid`, branch `main`, HEAD `1e4fb55d5b7b383d588c4dbb90c0e9c1f7bf7dca`, clean tracked working tree; `git fetch origin` showed 0 ahead / 0 behind `origin/main` (fetch only — no pull, merge, rebase, reset, stash, or branch change). The four documents remain local-only through `.git/info/exclude` lines 7–10 (AGENTS `:7`, project `:8`, design `:9`, task `:10`); the only tracked file under `data-engineering/` is `.gitkeep`.
- 2026-12-19: `docs/backend/Rasid-Backend-Master-Spec.md` verified at **v1.2.2** (dated 2026-12-18; changelog §0.2), Git blob SHA `f77b0445f6f31802d6391e81c481af253a7d37d3`; `docs/backend/Rasid-Backend-Implementation-Reference.md` references Master Spec v1.2.2 (line 4), Git blob SHA `ad2f09a9d31a3c36c50933dded44e04b33ef52e0` — both matching the values verified on GitHub. The Implementation Reference's PII scrub section (BD-90..93) records all four decisions as pending (⬜). `Rasid-Backend-Requests-to-DE-and-DS.md` remains absent (content/version `NOT_VERIFIED`, not reconstructed); `REQ-DE-*` citations except `REQ-DE-02` remain unverifiable. The 2026-12-17 v1.2.1 entries above remain historical.
- 2026-12-19: BD-90..93 verified in Master Spec §3.9 — BD-90 overlap policy (sort start ascending/length descending/pattern-file order, transitive merge of intersecting spans, adjacent spans separate, first match's placeholder, span bounds on the original text), BD-91 `pii-cases --json` contract (JSON `{patternsVersion,total,passed,failed,results:[{id,actual,pass}]}` in `cases.json` order, stderr diagnostics without input/output text, exit codes 0/1/2), BD-92 `digits_to_ascii` = ASCII/Arabic-Indic/Persian only with Devanagari a known-gap false-negative case, BD-93 zero-length matches fail closed at load (`id` only) and at runtime (`ScrubFailedException`); cross-checked against §12.1, §14 (`RASID_PII_PATTERNS_PATH`/`RASID_PII_CASES_PATH`), and §15.3 (Backend 2 parity gate). Recorded in design §18.5 with status `B1_PROPOSED_PENDING_TEAM_REVIEW` and linked to C-DE-01..07 (design §8.2) and DE-T-050.
- 2026-12-19: implementation evidence (read-only, distinguishing spec/code/integrated/tested/CI-enforced): **specification exists** (Master Spec v1.2.2 §3.9/§12.1; Implementation Reference marks Scrubber.cs/TextNormalizer.cs and the PII section ⬜ — 385 🟩 vs 441 ⬜ overall); **code exists** — `ai/rasid_ai/pii_gate.py` is a fail-closed gate over an injected scrubber callable (raises `ServiceError("pii_scrub_failed")`) with tests `test_pii_gate.py`/`test_pii_gate_http.py`, and `backend/` contains a .NET solution with `ScrubFailedException.cs`; **not integrated** — no `patterns.json`/`cases.json` files exist (`data-platform/` and `contracts/pii/` absent), no `pii-cases` CLI, no offset-map/normalization code, no `IScrubber`/`IPiiPatternsProvider` in .cs, `app.py` does not load patterns at startup, and `settings.py`/`ai/.env.example` read only `RASID_PII_PATTERNS_PATH` (no `RASID_PII_CASES_PATH` support); **not tested** — no parity tests, no ReDoS tests, no offset-map tests in `ai/tests/` or `backend/tests/` (the AI loader still reads only `modelSlug`/`vectorSize`, re-verified); **not CI-enforced** — `.github/workflows/backend-ci.yml` runs dotnet build/test, vulnerable-package check, and secret scan only (no `pii-cases` parity, no `verify-manifests`). Specified ≠ implemented ≠ integrated ≠ tested ≠ CI-enforced; none of this was modified.
- 2026-12-19: backlog re-verification (read-only Python): 28 unique cards; DONE=1 (DE-T-000), BLOCKED=5 (DE-T-001, DE-T-010, DE-T-011, DE-T-041, DE-T-090), TODO=22, IN_PROGRESS=0; priorities P0=9/P1=16/P2=3; 69 hard dependency edges equal to the 69 Mermaid arrows, no unknown IDs; 27 DE-FR + 10 DE-NFR = 37 with complete mapping to task §6; design §18.1 = 43 decision rows, §18.2 = 8 H rows, §18.3 = 20 TD rows, §18.5 = 17 rows; every relative Markdown link in the four documents resolves; all four files valid UTF-8 with no replacement characters, balanced fences, and consistent table columns. Changes in this batch: current-state Master Spec references updated to v1.2.2/2026-12-19 in AGENTS §1 items 6–7, project §1 (supplementary row, §13 list, dated re-inspection note), design §1/§8.2/§16/§18.5, task §1/DE-T-001; design §8.2 gained a dated BD-90..93 note and its C-DE-06 digit coverage corrected per BD-92; design §18.5 gained BD-90..93 rows and its intro now records which rows were verified against the Backend files; project DE-FR-009 aligned (BD-92 digits, BD-90..93 reference); task DE-T-050 card updated for BD-90..93/BD-91 (outputs, steps, acceptance, source). Versions remain 1.2; no task ID, status, priority, dependency, requirement, H/TD/X status, or approval was changed; all pending statuses preserved (`B1_PROPOSED_PENDING_TEAM_REVIEW`, `OPEN_QUESTION`, `RECOMMENDED_PENDING_TEAM_APPROVAL`, `PROPOSED_PENDING_APPROVAL`, `NOT_VERIFIED`); X-12 scope remains an unresolved team-process question; TD-AI-02 paths remain open.
- 2026-12-19: still unresolved and explicitly not changed: the Requests document and `REQ-DE-*` (except `REQ-DE-02`); the four-field embeddings contract vs the two-field AI loader — integration `OPEN_QUESTION`; the Qdrant payload schema and the namespace value (unpublished); X-12 scope; the canonical PII paths/mounts (TD-AI-02) and the absent `RASID_PII_CASES_PATH` consumer (Backend/CI, not AI); root Compose / root `.env.example` / root CI (Backend 2 — parity and manifest gates not implemented); `data-platform/` and `contracts/pii/` still absent; the C-DE-01..07 placeholder-list extensibility wording ("or others as needed") vs the Spec §12.1 allowed-list validation, recorded as a wording difference pending owner confirmation; H-04/X-12 activation and all B1 approvals remain pending. The historical entries above remain as recorded.
- Date: 2026-12-20; documentation alignment audit at `D:\Rasid`, branch `main`, local HEAD `1e4fb55d5b7b383d588c4dbb90c0e9c1f7bf7dca`, clean tracked working tree. `git fetch origin` (fetch only — no pull, merge, rebase, reset, stash, checkout, or branch change) advanced `origin/main` to `a14443a62fa1dc23dc4a2f5bce0e0824707010f3`: local is 0 ahead / 32 behind. The 32 new commits touch only `docs/data-science/*` and `ai/*` (Data Science track); `docs/backend/`, `docs/Rasid-Architecture-v1.0-Final.md`, `docs/Rasid-Team-Decisions-Register.md`, and `.github/workflows/backend-ci.yml` are byte-identical to the 2026-12-19 record (same blob SHAs). The four documents remain local-only through `.git/info/exclude` lines 7–10 (AGENTS `:7`, project `:8`, design `:9`, task `:10`); the only tracked file under `data-engineering/` is `.gitkeep`.
- 2026-12-20: source re-verification (actual values from this run): Architecture blob `4ee9db1407f9e77d75daf8a4922bbe348483c7e6`, raw SHA-256 `4564837efef4eccf174e61bb752d78ce8daa00c3055c8283afefe4d4ca7f4b93` (matches the 2026-11-03 record); Register blob `3c8f00c10c2294e4ad0f6685720a5ae6cd47b996`, raw SHA-256 `4c2d50b65beebe8c8f0f8630cc92d7cbf94b99b1324fffb2ab598d42a70b152c` (matches the 2026-12-17 record); Master Spec **v1.2.2** (title line 1; changelog §0.2 line 48) blob `f77b0445f6f31802d6391e81c481af253a7d37d3`, raw SHA-256 `1c925f8e3144629fe2f2088ecd447357ae20a21ddf32106ef100a70b4ab010fa`; Implementation Reference cites v1.2.2 (line 4) blob `ad2f09a9d31a3c36c50933dded44e04b33ef52e0`, raw SHA-256 `89cf05e7171afa004a2bd0163ee98530982cd37a5e33748b2cf5425bfa5e2319` — all four byte-identical on `origin/main` `a14443a`; no newer Spec version exists on any ref (the last Spec commit `a2472f4` is contained in `origin/main` and every remote branch). `Rasid-Backend-Requests-to-DE-and-DS.md` is **NOT_FOUND** (absent on `origin/main` too; not reconstructed); `REQ-DE-*` except `REQ-DE-02` remain unverifiable. The 2026-12-17 v1.2.1 and 2026-12-19 entries above remain historical.
- 2026-12-20: mandatory PII contract re-review (Master Spec §3.9 lines 227–236, §11 lines 676–689, §12.1 lines 693–702, §14 line 746, §15.3 lines 798–805 vs the four DE documents) — every item matches: normalization order `digits_to_ascii` → `strip_diacritics` → `strip_tatweel`, detection only, replacement on the original through a mandatory offset map (§12.1); the closed placeholder list of eight with the Backend fail-load validation from the allowed list (§12.1); the shared regex dialect (no lookarounds, backreferences, atomic groups, conditionals, balancing groups, possessive quantifiers, Python named groups, `\p{...}`, `\Z`, multiline `$`/`\b`, `\d`/`\s`/`\w`; only the embedded `(?i)`; mandatory ReDoS tests) (§12.1); BD-90 overlap merge policy, BD-91 `pii-cases --json` contract (Python 3.11+ stdlib only, no network/keys, stdout `{patternsVersion,total,passed,failed,results:[{id,actual,pass}]}` in `cases.json` order, exit codes 0/1/2), BD-92 digits ASCII/Arabic-Indic/Persian only with Devanagari a known-gap false-negative case, BD-93 zero-length matches fail closed at load (`id` only) and at runtime (`ScrubFailedException`) — all present and consistent in design §8.2/§18.5, project DE-FR-009, and the DE-T-050 card; `RASID_PII_PATTERNS_PATH`/`RASID_PII_CASES_PATH` (§14) match design §16 and project §9; the Backend 2 parity and `verify-manifests` gates (§15.3) match design §14/§15. No change was made to any PII rule; no placeholder was added.
- 2026-12-20: C-DE-01..07 status protection re-verified against the actual sources — Master Spec §3.9 note (line 229) and §0.2 (line 48) both record `C-DE-01..07 = B1_PROPOSED_PENDING_TEAM_REVIEW` until formal team review/approval, with the review preceding any code; the Team Decisions Register contains no `X-12`, `C-DE`, `BD-9x`, or `BE-T-001` entry; Spec §17 X-12 (line 848) covers formal team approval of H-04 and H-07 (and H-02/H-03 from Backend's side) while BE-T-001 (line 858) is the session to approve BD/CHG/X-10/X-12 — so the recorded team-process question about X-12's scope over the B1 values (design §18.5 X-12) remains open and unchanged. No status was promoted anywhere; no X-13, BD-94, or newer specification version exists or was invented; the C-DE-04 wording difference remains recorded as pending Backend 1 owner confirmation (2026-12-19 entry above).
- 2026-12-20: implementation evidence at `origin/main` `a14443a` (read-only) — unchanged since 2026-12-19: `data-platform/` and `contracts/pii/` absent (`patterns.json`/`cases.json` do not exist), no `pii-cases` CLI anywhere in `ai/`, `backend/`, or `.github/`, no `IScrubber` in `backend/`, `settings.py`/`ai/.env.example` still expose only `RASID_PII_PATTERNS_PATH` (no `RASID_PII_CASES_PATH` consumer), `backend-ci.yml` still runs only dotnet build/test, vulnerable-package check, and secret scan (no parity, no manifest gate), and `ai/rasid_ai/pii_gate.py` (fail-closed gate) is still present. **Changed:** `ai/rasid_ai/embeddings_config.py` now requires all four shared fields (`modelId`, `version`, `modelSlug`, `vectorSize`; DS fix `737303b`) — the "two-field loader" gap recorded on 2026-12-17/19 is closed on the AI side; `queryPrefix`/`passagePrefix` (BD-06) are still not read and the C-DE-13 written shared-contract agreement is still absent, so the integration `OPEN_QUESTION` narrows to the prefixes and that agreement (design §9.2 and §18.5 BD-06 updated with the dated re-verification). None of this was modified. (Historical snapshot at that inspection time: the `data-platform/`/`contracts/pii/` absence recorded here was superseded later on 2026-12-20 by the DE-T-050 implementation entries below.)
- 2026-12-20: backlog re-verification (read-only Python, exit 0): 28 unique cards; DONE=1 (DE-T-000), BLOCKED=5 (DE-T-001, DE-T-010, DE-T-011, DE-T-041, DE-T-090), TODO=22, IN_PROGRESS=0; priorities P0=9/P1=16/P2=3; 69 hard dependency edges equal to the 69 Mermaid hard arrows with no unknown IDs and no cycles; 27 DE-FR + 10 DE-NFR = 37 with complete mapping to task §6 (no missing/extra IDs); design §18.1 = 43 rows, §18.2 = 8, §18.3 = 20, §18.5 = 17; every relative Markdown link resolves; all four files valid UTF-8 with no replacement characters, balanced fences, and consistent table columns; exactly four documents plus `.gitkeep` in the folder; no standalone `APPROVED` next to any B1 row. Changes in this batch: verification dates advanced to 2026-12-20 in AGENTS §1 items 6–7, project §1 (last updated, supplementary row, §13 references), design §1 (version/date, status, supplementary rows, the dated re-inspection paragraph), and task §1; a new dated 2026-12-20 re-inspection paragraph in project §1; a dated loader re-verification in design §9.2 (two sentences) and the design §18.5 BD-06 row; a 2026-12-20 CI re-verification note in design §15; a §18.5 intro sentence recording the 2026-12-20 re-verification; these §8 entries. Versions remain 1.2; no task ID, status, priority, dependency, requirement, H/TD/X status, or approval was changed; all pending statuses preserved (`B1_PROPOSED_PENDING_TEAM_REVIEW`, `OPEN_QUESTION`, `RECOMMENDED_PENDING_TEAM_APPROVAL`, `PROPOSED_PENDING_APPROVAL`, `NOT_VERIFIED`); historical 2026-11-03/12-11/12-17/12-19 entries untouched; X-12 scope and TD-AI-02 paths remain open.
- 2026-12-20: still unresolved and explicitly not changed: the Requests document and `REQ-DE-*` (except `REQ-DE-02`); `queryPrefix`/`passagePrefix` (BD-06) vs the AI loader and the absent C-DE-13 written agreement; the Qdrant payload schema and the namespace value (unpublished); X-12 scope (Spec §17 X-12 vs BE-T-001) — one recorded formal team approval explicitly covering C-DE-01..07 and BD-90..93 remains the single start gate for DE-T-050 coding (Spec §0.2: review precedes any code); the canonical PII paths/mounts (TD-AI-02) and the absent `RASID_PII_CASES_PATH` consumer (Backend/CI, not AI); root Compose / root `.env.example` / root CI (Backend 2 — parity and manifest gates still not implemented at `origin/main` `a14443a`); `data-platform/` and `contracts/pii/` still absent; the C-DE-04 placeholder-list extensibility wording ("or others as needed") vs the Spec §12.1 closed allowed-list validation, pending Backend 1 owner confirmation; local `main` is 32 commits behind `origin/main` (no pull performed, no branch change); H-04/X-12 activation and all B1 approvals remain pending. The historical entries above remain as recorded.
- 2026-12-20: DE-T-050 implementation evidence (this execution). **Approval basis:** owner-reported team approval covering C-DE-01..07 and BD-90..93 for this execution, recorded here only; no approver name, message link, meeting ID, or approval timestamp beyond the verification date 2026-12-20 was invented, and Backend-owned documents keep `C-DE-01..07 = B1_PROPOSED_PENDING_TEAM_REVIEW` unchanged (they were not modified). **Branch state:** `git fetch origin` (fetch only) advanced `origin/main` from `a14443a` to `7fa4419adfa67fdf3cf285d061c4261781c5bf2d` (4 DS-only commits: CODEOWNERS, `ai/`, `docs/data-science/`); the four authoritative documents stayed byte-identical (Architecture blob `4ee9db14`, Register `3c8f00c1`, Master Spec **v1.2.2** blob `f77b0445`, Implementation Reference `ad2f09a9`). Branch `feature/de-t-050-pii-patterns` created from `origin/main` at `7fa4419`; local `main` left untouched at `1e4fb55d5b7b383d588c4dbb90c0e9c1f7bf7dca`; tracked tree was clean before the branch was created; no reset, force, merge, or rebase was performed. **Created (DE-owned, untracked, not staged, not committed):** `data-engineering/contracts/pii/patterns.json` (version `1.0.0`, 13 patterns, no `flags` field, all eight placeholders used), `data-engineering/contracts/pii/cases.json` (40 hand-computed cases), `data-engineering/contracts/pii/HANDOFF.md` (Backend 1/2 + DS handoff with the explicit non-parity/non-enforcement statement), `data-engineering/pii/{__init__,__main__,normalize,dialect,loader,engine,cli}.py` (Python 3.11+ standard library only, no network, no keys), `data-engineering/pii-cases` (BD-91 launcher), `data-engineering/tests/{test_normalize,test_loader,test_engine,test_cli,test_redos,test_contract_files}.py`. **Evidence:** `python -m unittest discover -s data-engineering/tests` → `Ran 180 tests … OK` (180 passed, 0 failed, 0 errors, 0 skipped, ≈5.4 s); `python data-engineering/pii-cases --json` from the repository root → exit code `0`, `{"patternsVersion":"1.0.0","total":40,"passed":40,"failed":0}`, empty stderr; JSON validity, the closed placeholder allow-list, the exact normalization order, the forbidden-construct scan, and the BD-93 zero-length probe all pass inside the suite. ReDoS: no shipped pattern quantifies a group with an unbounded `*`/`+` (static guard) and adversarial 10 000-character inputs scrub in ≤0.21 s against a 5 s test bound. **Scope:** no Backend/DS/Frontend/Flutter/UX file, no root Compose, no root `.env.example`, no root CI, no `rasid-ai`, and no `docs/` file was modified; the four local DE documents remain local-only through `.git/info/exclude` lines 7–10 and were not staged; no commit, no push, no PR. **Open questions recorded for the owners (not invented):** (Q1) the Spec defines no default paths for `pii-cases --json`, so this reference resolves them to `data-engineering/contracts/pii/{patterns,cases}.json` relative to the current working directory; (Q2) the exact semantics of `patternIds` beyond field existence — this reference treats it as traceability metadata only, with `pass` = literal `actual == expected` per BD-91; (Q3) whether the strict load validation (unknown/empty keys, empty arrays, duplicate ids, dangling `patternIds`) must be mirrored in .NET. **Counts after this entry:** 28 cards; DONE=1 (DE-T-000), BLOCKED=5 (DE-T-001, DE-T-010, DE-T-011, DE-T-041, DE-T-090), IN_PROGRESS=1 (DE-T-050), TODO=21; priorities unchanged P0=9/P1=16/P2=3; 69 dependency edges unchanged. DE-T-050 stays `IN_PROGRESS`, not `DONE`: the DE-owned artifacts, tests, and handoff are delivered, but Backend 2 .NET/Python parity evidence and DS AI-side fail-closed enforcement evidence are external and belong to DE-T-110; no completeness of PII detection is claimed, and the test fixtures are synthetic reserved-safe strings, not real personal data.
- 2026-12-20: workspace relocation (same execution, branch `feature/de-t-050-pii-patterns`). All DE work is consolidated under `data-engineering/`: the four canonical documents moved from `data-engineering/*.md` to `data-engineering/docs/*.md` (new local-only documentation folder, contents preserved), and the DE-T-050 implementation moved from repository-root `data-platform/` to `data-engineering/` (`contracts/pii/`, `pii/`, `tests/`, `pii-cases`); the emptied `data-platform/` directory was removed. All 21 moved files were byte-identical at the moment of the move (SHA-256 verified before any edit); afterwards only path references were updated — the CLI default directory (`data-engineering/contracts/pii/`, relative to the current working directory), launcher/`__main__` docstring examples, the `test_cli.py` path-variable name, HANDOFF.md artifact paths, the relative links in the four documents (`../docs/` → `../../docs/`), the AGENTS.md documentation-system paths, and the current-path statements in design §8.2 and the DE-T-050 bullet above. `.git/info/exclude` lines 7–10 now exclude `data-engineering/docs/AGENTS.md`, `project.md`, `design.md`, `task.md` (verified with `git check-ignore`); the implementation files remain visible as untracked; tracked tree clean; nothing staged, committed, or pushed. **TD-AI-02 distinction:** the current local working path is `data-engineering/contracts/pii/`; the previously proposed architectural path was `data-platform/contracts/pii/`; the final shared repository layout remains pending TD-AI-02 — this relocation does not approve or close TD-AI-02. **Validation after the move:** `python -m unittest discover -s data-engineering/tests` → `Ran 180 tests … OK` (0 skipped); `python data-engineering/pii-cases --json` from the repository root → exit `0`, `total=40 passed=40 failed=0`, empty stderr (exit `2` with empty stdout on a missing file re-verified); `python -m compileall -q data-engineering` → exit `0`; all 14 relative Markdown links in the four documents resolve; imports verified. Historical §8 entries and dated inspection narratives were not rewritten. DE-T-050 remains `IN_PROGRESS` (external DE-T-110 evidence still outstanding); counts unchanged: DONE=1, BLOCKED=5, IN_PROGRESS=1, TODO=21; 69 dependency edges unchanged.
- 2026-12-20: bootstrap, Python 3.11 verification status, and DE-T-050 status correction (same branch, no commit/push/stage). **Bootstrap:** created local-only `data-engineering/AGENTS.md` (points agents working anywhere in `data-engineering/` to the canonical `docs/AGENTS.md`, `docs/project.md`, `docs/design.md`, `docs/task.md` in order; states DE ownership of the whole directory, the authoritative status of canonical `docs/AGENTS.md`, and the no-other-track/no-root-Config/no-commit-without-authorization limits) and added `/data-engineering/AGENTS.md` to `.git/info/exclude` alongside the existing four `data-engineering/docs/` exclusions (all five verified ignored via `git check-ignore`; implementation files remain visible untracked). **Python 3.11:** `Python 3.11 execution = NOT_VERIFIED` — only Python 3.13.14 (Store, `C:\Users\TECHNICIAN\AppData\Local\Microsoft\WindowsApps\…\python.exe`) is installed; no `py` launcher, no `python3.11`, and no standard 3.11 install paths exist, and nothing was installed. Static review instead: every file under `data-engineering/pii/`, `data-engineering/tests/`, and `data-engineering/pii-cases` parses under the Python 3.11 grammar (`ast.parse(..., feature_version=(3,11))`) with no post-3.11 standard-library APIs found (the only flagged tokens are `IO.reconfigure`, 3.7+, and a comment false-positive); this is not a 3.11 test run. Remaining verification, once 3.11 is available: `py -3.11 -m unittest discover -s data-engineering/tests` and `py -3.11 data-engineering/pii-cases --json` (plus exit codes 0/1/2, explicit `--patterns`/`--cases`, and `py -3.11 -m compileall -q data-engineering`). **DE-T-050 status correction:** the completion rationale recorded in the two entries above is corrected — per this card's Acceptance, Verification, and Blocking condition, Backend 2 .NET/Python parity, Backend CI gates, and DS H-01 fail-closed enforcement are DE-T-110 external evidence and were never DE-T-050 blockers. All DE-owned criteria are met and re-verified today: `patterns.json` (schema, version `1.0.0`), `cases.json` (40 cases), the Python reference implementation, the working `pii-cases` CLI, 180 passing Python tests, and a complete `HANDOFF.md` at the current `data-engineering/` paths. `HANDOFF_PREPARED_NOT_YET_DELIVERED`: the handoff document exists locally, but actual delivery to Backend 1, Backend 2, and DS is **not evidenced** — the implementation is uncommitted and local-only, so no receiving track can access these files yet, and no message, recipient, approval, or PR is recorded or invented. DE-T-050 therefore remains `IN_PROGRESS` for that precise reason only (Acceptance requires the patterns/cases to be delivered with a version to Backend 1/2 and DS), and becomes `DONE` once delivery is evidenced. **Distribution checklist (ready to send once the files are shared through the owner-approved channel):** (1) Backend 1 — `data-engineering/contracts/pii/patterns.json` + `cases.json` (v`1.0.0`), HANDOFF.md §11 Backend 1 list, answers needed on Q1–Q3; (2) Backend 2 — parity gate comparing .NET output with `python data-engineering/pii-cases --json` over the 40 cases, pinned to `1.0.0`; (3) DS — H-01 fail-closed enforcement in `rasid-ai` against the shared contract, evidence routed to DE-T-110. Counts unchanged: DONE=1, BLOCKED=5, IN_PROGRESS=1 (DE-T-050), TODO=21; 69 dependency edges unchanged; historical entries above preserved unaltered.
- 2026-12-20: DE-T-050 LOW-findings corrections and Python 3.11.9 verification refresh (independent code review follow-up; no commit/push/stage; `patterns.json`/`cases.json` and engine/normalization behavior untouched). **Dialect hardening (`data-engineering/pii/dialect.py`):** (1) a bare `(?i)` is now accepted only at the very beginning of a pattern — a later `(?i)` raises `DialectError` ("only a leading (?i) is allowed") at load; (2) `(?#...)` comment groups are now rejected (Python-only construct, unsupported by .NET `Regex`). Escaped characters and character-class content remain literal (no false positives), covered by new regression tests in `test_loader.py` (`test_leading_bare_i_flag_accepted`, `test_non_leading_i_flag_rejected`, `test_i_flag_inside_character_class_is_literal`, `test_escaped_paren_i_is_literal`, `test_comment_group_rejected`, `test_comment_syntax_inside_character_class_is_literal`). **HANDOFF.md refreshed:** §6 now lists comment groups and the leading-only `(?i)` rule; §9 records the Python 3.11.9 results alongside the preserved Python 3.13.14 record, clearly distinguished. **Validation on Python 3.11.9 (`py -3.11 data-engineering/tests` via unittest discover `-s data-engineering/tests`):** `Ran 186 tests … OK` — 186 passed (original 180 + 6 new regression tests), 0 failed/errors/skipped; `py -3.11 data-engineering/pii-cases --json` → exit `0`, `patternsVersion=1.0.0 total=40 passed=40 failed=0`, empty stderr; `py -3.11 -m compileall -q data-engineering` → exit `0`; all 13 shipped patterns remain valid under the hardened scanner. This supersedes the `Python 3.11 execution = NOT_VERIFIED` status recorded above. DE-T-050 remains `IN_PROGRESS`; handoff delivery to Backend 1/2 and DS is still not evidenced (`HANDOFF_PREPARED_NOT_YET_DELIVERED`) — not DONE. Counts unchanged: DONE=1, BLOCKED=5, IN_PROGRESS=1 (DE-T-050), TODO=21; 69 dependency edges unchanged; historical entries preserved.
- 2026-12-20: documentation reconciliation — Gitleaks correction, final delivery, and owner-reported handoff (DE-T-050 remains `IN_PROGRESS` pending recipient acknowledgements/delivery evidence; not DONE). **Gitleaks incident:** CI `secret-scan` flagged the synthetic fixture in case `secret_api_key_underscore` (the original synthetic key-like fixture value) as a generic-api-key **false positive** — no real credential was involved. Correction: the fixture value was changed to `api_key=TESTTESTTESTTEST` (expected `[SECRET]` unchanged; still one deterministic synthetic case) and the original 10-commit branch history was rewritten (interactive rebase, first commit edited only) so the flagged value no longer exists in branch history; no Gitleaks allowlist/suppression was added and the scanner was not disabled. The pre-rewrite history is retained only in local backup branch `backup/de-t-050-before-gitleaks-fix` at `4e28ca9fe3a25b5333d19458538e620ac715f16c`, which was not pushed. **Final delivery:** PR #87 (`feature/de-t-050-pii-patterns` → `main`) merged on 2026-12-20, merge commit `23167d091af76e6014a42be735d8586ccb188e61` (parents `0af0e867962429316111e884f6245577435dc77b` + final branch HEAD `67c4e27257e00adb31794f7eb159a9322111f40d`); the 10 meaningful commits were preserved (rewritten SHAs): `8755050` feat(de): add PII patterns and test cases; `7511c7f` feat(de): implement PII normalization with offset mapping; `f0e788b` feat(de): validate shared regex dialect; `7411f95` feat(de): load and validate PII contracts; `eb7ae94` feat(de): implement deterministic PII scrubbing engine; `01c7d83` feat(de): add PII reference CLI; `12829a3` test(de): cover contract and loader validation; `3f83f08` test(de): cover normalization and scrubbing engine; `f3850c7` test(de): cover CLI behavior and ReDoS resistance; `67c4e27` docs(de): add PII implementation handoff. 17 files added, 0 deletions; both GitHub checks passed on the final head (`secret-scan`, `backend-build-test`). **Handoff (owner-reported, not independently verified by DE):** message sent 2026-12-20 via the team group to Backend 1, Backend 2, and Data Science; recipient acknowledgements and technical reviews remain pending. DE-T-050 stays `IN_PROGRESS` until those acknowledgements/delivery evidence are recorded; Backend 2 parity and DS H-01 enforcement remain DE-T-110. Design §8.2 test count corrected to 186 (current implementation); earlier dated entries keep their as-of counts. Counts unchanged: DONE=1, BLOCKED=5, IN_PROGRESS=1 (DE-T-050), TODO=21; 69 dependency edges unchanged; historical entries preserved.
- 2026-12-20: DE CI readiness audit completed and CI implementation started (new card **DE-T-072**, `IN_PROGRESS`). **Audit (read-only) findings:** `.github/workflows/` contained only `backend-ci.yml` (triggers `pull_request`/`push` → `main`, no workflow-level `paths`, jobs `backend-build-test` and `secret-scan`); `data-engineering/` has no `pyproject.toml`/requirements and needs none (standard library only, Python 3.11+); the verified DE commands are `python -m unittest discover -s data-engineering/tests` (186 tests OK), `python data-engineering/pii-cases --json` (exit 0, 40/40), and `python -m compileall -q data-engineering/pii data-engineering/tests` (exit 0) from the repository root; `backend/Rasid.sln` exists so the .NET job really runs on every PR today. **Implementation (working tree, not committed):** created `.github/workflows/de-ci.yml` (job `de-pii-tests`, ubuntu-latest, `actions/checkout@v7` with `fetch-depth: 0`, `actions/setup-python@v7` with Python 3.11, no pip install, step-level conditions, no workflow-level `paths`, read-only `contents: read`, 10-minute timeout, concurrency group `de-ci-${{ github.ref }}`) and updated `.github/workflows/backend-ci.yml` (same triggers; exact job names `backend-build-test` and `secret-scan` preserved; `secret-scan` unchanged in behavior and uncontrolled by paths; `fetch-depth: 0` plus an in-job changed-file detection step; .NET restore/build/test/vulnerability/upload steps gated with step-level `if` on `backend/` or `backend-ci.yml` changes for PRs and unconditionally on `main` pushes). Path sets are limited to paths that exist: `data-engineering/**` + `.github/workflows/de-ci.yml` for DE and `backend/**` + `.github/workflows/backend-ci.yml` for Backend; no shared contract path outside these was found that DE tests read at runtime. **Local verification:** 186/186 DE tests OK (Python 3.11.9), PII CLI 40/40 exit 0, compileall exit 0; both workflow YAML files parse (PyYAML 6.0.3) with no workflow-level paths filter and every step condition referencing an existing step id; the path-detection simulation gives de/backend = (True/False) for DE-only, (False/True) for Backend-only, (True/True) for mixed changes. Required check names were not renamed. **Open for the owner:** making `de-pii-tests` a required check (branch-protection change), whether Backend CI should skip .NET for DE-only PRs (implemented as approved), and CODEOWNERS review behavior (unchanged; auto-requests `mohamedeltramsy71-dev` via the `*` rule). DE-T-050 (and its records) unchanged. Counts after this entry: 29 cards; DONE=1, BLOCKED=5, IN_PROGRESS=2 (DE-T-050, DE-T-072), TODO=21; P0=9/P1=17/P2=3; 70 dependency edges.
- 2026-12-20: defensive CI fix (DE-T-072 remains `IN_PROGRESS`; branch `feature/de-ci-workflows`; no commit/push/PR). Added `set -euo pipefail` as the first command of both `Detect changed paths` bash scripts in `.github/workflows/backend-ci.yml` and `.github/workflows/de-ci.yml` so an unexpected `git diff` failure can no longer be swallowed into a silent `false` (which would have skipped tests while the check stayed green). All detection logic, path patterns, action versions, job names, triggers, and permissions are unchanged. **Verification:** both YAML files parse (PyYAML); both detection scripts contain `set -euo pipefail`; 186/186 DE unit tests OK (Python 3.11.9); PII CLI 40/40 exit 0; compileall exit 0; the final diff covers only the two workflow files, nothing is staged or committed, and the counts are unchanged: 29 cards; DONE=1, BLOCKED=5, IN_PROGRESS=2 (DE-T-050, DE-T-072), TODO=21; P0=9/P1=17/P2=3; 70 edges.
- 2026-12-20: DE-T-072 completed and delivered. PR #89 (`feature/de-ci-workflows` → `main`) merged as `a3a0b43dceac4f103d02f876f43197e97e91a906` (parents `6cfc6cf0…` + `8b26fbcd…`); the DE CI (`de-pii-tests`) and Backend CI (`backend-build-test`, `secret-scan`) all succeeded on `main` (verified via check-runs). Evidence: 186/186 DE unit tests passed, 40/40 PII cases passed, compileall passed (Python 3.11.9). DE-T-072 changed from `IN_PROGRESS` to `DONE`; DE-T-050 remains `IN_PROGRESS`. Counts after this entry: 29 cards; DONE=2 (DE-T-000, DE-T-072), BLOCKED=5 (DE-T-001, DE-T-010, DE-T-011, DE-T-041, DE-T-090), IN_PROGRESS=1 (DE-T-050), TODO=21; P0=9/P1=17/P2=3; 70 dependency edges unchanged; historical entries preserved.
- 2026-12-21: DE-T-050 PII Partial Redaction Guard / UTF-16 / address update (approved by DE and Backend; DE-T-050 stays `IN_PROGRESS` pending Data Science review and the acceptance conditions; no commit/push/merge; branch `feature/de-t-050-partial-redaction-guard` based on latest `origin/main`). **Changes:** (1) UTF-16 semantics for bounded quantifiers via `normalize.to_utf16_view()` (astral characters become surrogate pairs for detection; output rebuilt from the original text); (2) `address_labeled` value `[^\n]{5,70}` → `[^\n]*` (to the end of the line); (3) Partial Redaction Guard in `engine.py` on BD-90 merged spans for exactly `token_labeled`, `password_labeled`, `session_labeled`, `secret_labeled`, `id_labeled`, `account_labeled`, `card_labeled`, with `address_labeled`, `email`, all `phone_*` and `token_jwt` exempt: the character right after the span must be an approved delimiter (space, tab, NBSP, newline incl. `\r`, `، . ; : ! ؟ , ?`) or end of input, else `ScrubFailedError`. A guarded match ending inside a larger span is fully covered and is not checked. (4) 11 success-only cases added to `cases.json` (40 → 51): astral inside a bounded span, exact UTF-16 max, address to end of line (English/Arabic/astral), diacritic/tatweel after a value, emoji offsets, NBSP, and comma/Arabic-comma after `id`. Failure scenarios are Python unit tests only (`tests/test_partial_redaction.py`, 29 tests) and are documented in HANDOFF §5.1 for .NET parity. **Results (Python 3.11.9):** 215/215 unit tests OK; `pii-cases --json` exit 0, `total=51 passed=51 failed=0`; compileall exit 0. **Open conflict reported, not decided:** the card's "any pattern change bumps version" rule vs Backend tests pinning `PatternsVersion == "1.0.0"`; `patterns.json` stays `1.0.0` and HANDOFF Q4 records it for Backend/owner. Files touched: `pii/normalize.py`, `pii/engine.py`, `contracts/pii/patterns.json` (address regex only), `contracts/pii/cases.json` (11 added cases), `tests/test_partial_redaction.py` (new), `tests/test_contract_files.py` (case count), `contracts/pii/HANDOFF.md`, plus this local document. Counts unchanged: 29 cards; DONE=2, BLOCKED=5, IN_PROGRESS=1 (DE-T-050), TODO=21; P0=9/P1=17/P2=3; 70 edges.
- 2026-12-21: Partial Redaction Guard correction (review-confirmed partial disclosure). **Gap:** the first implementation kept only the guarded id of the match reaching the merged span end, so an extending exempt match cleared it. With the shipped patterns, `"token " + "a"*128 + "@x.com" + "_SECRET9"` returned `[TOKEN]_SECRET9`, leaving the value continuation visible. **Fix (`pii/engine.py`):** `Span.guard_id` replaced by `guard_ids: frozenset[str]` (compare=False); every guarded contributor is unioned into its merged span regardless of extension, same end, or containment; the span end is checked once and the error id is the first guard id alphabetically. BD-90 sorting/merge/winner semantics unchanged; guard scope (7 patterns) and exemptions unchanged. **Tests (`tests/test_partial_redaction.py`):** the failing case is now a regression test, the delimiter variant (`… + " _SECRET9"` → `[TOKEN] _SECRET9`) stays a success case, plus direct contributor-survival tests (extension, containing match, multiple guarded ids) and a deterministic-error-id test. **Results (Python 3.11.9):** 222/222 unit tests OK; `pii-cases --json` exit 0, `total=51 passed=51 failed=0`; compileall exit 0. `patterns.json`/`cases.json` and `PatternsVersion` unchanged (Q4 still open). HANDOFF §5.1 updated with the cause, the fix, and the .NET parity scenarios. DE-T-050 stays `IN_PROGRESS`; no commit/push/merge.
- 2026-12-21: Egyptian National ID investigation (Data Science note). **Reproduced** with the current reference: `الرقم القومي: 29901011234567` → `الرقم القومي: 299[PHONE]`. **Cause (traced):** `id_labeled` has no `الرقم القومي` alternative (its Arabic labels are only `الهوية`/`هوية`), so the only match is `phone_eg_local` on the 11-digit tail starting at `01` (view[17:28]); no merge, winner `[PHONE]`. It is **not** a BD-90/merge, normalization or offset-map bug: `National ID:`, `ID:`, `nid` and `الهوية:` all produce a single merged span `0..end` with winner `[ID]` and guard `id_labeled`. **Contract review:** no authoritative v1 source explicitly requires the label `الرقم القومي`; the 14-digit value is within `id_labeled`'s digits-only `[0-9]{6,20}` when a supported label is present, and the unlabeled case is documented limitation 5. **Classification: enhancement (Arabic label coverage), not a contract bug in the engine.** In-memory simulation only (patterns.json untouched): adding `الرقم القومي|رقم قومي` fixes the case (`[ID]`), keeps the guard fail-closed for a non-delimiter tail (`ScrubFailedError(id_labeled)`), and causes zero regressions over the 51 shipped cases. Any adoption needs the owner's decision plus the `patternsVersion` question (Q4). No file changed by this investigation; DE-T-050 stays `IN_PROGRESS`; no commit/push/merge.
- 2026-12-21: Final v1.1.0 PII update (DE + Backend + DS review; DE-T-050 stays `IN_PROGRESS` pending Backend/.NET parity, DS integration acceptance, H-01 fail-closed; no commit/push/merge/PR). **Patterns (`contracts/pii/patterns.json`, now `patternsVersion = 1.1.0`, previously `1.0.0`):** `address_labeled` value `[^\n]*` (end of line); `id_labeled` gains the Arabic labels `الرقم القومي` and `رقم قومي` with the same supported separators (`[ \t\u00a0]+`). No new field, no schema change, 8 placeholders unchanged, no zero-length pattern, dialect clean. **Cases (`contracts/pii/cases.json`, 51 → 56):** five National ID success cases (Arabic label, short label, NBSP separator, trailing punctuation, overlap with `phone_eg_local`) all verified to output `[ID]` with no digit of the value remaining. `cases.json` has no version field by contract, so it was not given one. **Reference implementation:** no engine change was needed for this update (UTF-16 view, BD-90 and the `guard_ids` guard were already in place from the two previous entries). **Tests:** National ID class added (`test_partial_redaction.py`) covering full redaction, no remaining digits, ID/phone overlap, guard failure on continuation, and the DS15 unlabeled known gap (`29901011234567` → `299[PHONE]`); contract case count updated to 56. **Results (Python 3.11.9):** 229/229 unit tests OK; `pii-cases --json` exit 0, `total=56 passed=56 failed=0`, `patternsVersion=1.1.0`; compileall exit 0; `git diff --check` clean. **Q4 closed** by the owner's decision (1.1.0); Backend must update its pinned `"1.0.0"` expectations in its own track. **Enhancement candidates excluded from v1** (documented in HANDOFF §10): parenthesised/dotted phones, Unicode email, OTP/Arabic codes, CVV/PIN, unlabeled card, passport, zero-width normalization, multiline OCR, indexed placeholders. Local-only files (`AGENTS.md`, `docs/*.md`) remain unstaged. Counts unchanged: 29 cards; DONE=2, BLOCKED=5, IN_PROGRESS=1 (DE-T-050), TODO=21; P0=9/P1=17/P2=3; 70 edges.
- 2026-12-21: the two NON-BLOCKING findings of the final v1.1.0 review were addressed. (1) `cases.json` case `national_id_short_arabic_label`: `patternIds` corrected to `["id_labeled","phone_eg_local"]` (the actual match set; input/expected and all other cases unchanged). (2) `pii/engine.py`: `ScrubFailedError` docstring now states it is raised for a runtime zero-length match (BD-93) or a Partial Redaction Guard failure — no implementation or exception behavior changed. No other file touched; `patternsVersion` and the schemas unchanged. Verification (Python 3.11.9): `cases.json` valid JSON and loads; 229/229 unit tests OK; `pii-cases --json` exit 0 with 56/56; `git diff --check` clean; nothing staged. DE-T-050 stays `IN_PROGRESS`; no commit/push/merge.
- 2026-12-21: v1.1.0 delivery. Commit `b0f70f11ca15d0bf45b00d822c577ecdf5cdeade` (`feat(de): release PII contract v1.1.0 with UTF-16 guard`, 7 files, +660/−21) pushed to `feature/de-t-050-partial-redaction-guard`; **PR #96** opened to `main`: https://github.com/Ali-Ahmed-Farag/Rasid/pull/96 (not merged; Backend parity and DS acceptance still required). **CI on the PR head:** `de-pii-tests` = success; `secret-scan` = success; `backend-build-test` = **failure** (external, Backend-owned): 58 failures in `Rasid.Infrastructure.Tests` + 1 in `Rasid.Api.IntegrationTests`, caused by (a) Backend tests pinning `PatternsVersion == "1.0.0"` (`PiiPatternsProviderTests`, `ScrubberTests:68`, `PiiWiringTests`) and (b) `Known_gap_bounded_quantifier_counts_utf16_units_not_code_points` still expecting the old bounded address (`[ADDRESS]` + astral tail) instead of the approved `[^\n]*` end-of-line behavior. Both are the declared Backend actions in PR #96; no Backend file was modified by DE. The five local-only files were not committed. DE-T-050 stays `IN_PROGRESS`.
- 2026-12-22: PR #96 merged reconciliation. **PR #96 MERGED** into `main`; merge commit `249aeeef476c91e5de2348eff17a18ac9706a25b` (independently verified: it exists locally, is an ancestor of `origin/main` (which has since advanced to `33f346a` via PR #101), and the GitHub API reports `merged=True`, merged at 2026-12-21T22:33:20Z). **Post-merge CI on the merge commit (verified via check-runs):** `de-pii-tests` success, `backend-build-test` success, `secret-scan` success, `ds-build-test` success (Data Engineering CI, Backend CI and Data Science CI all green). **Backend parity (owner-supplied evidence, recorded as verified):** Python/.NET parity 56/56 cases at `patternsVersion 1.1.0`, Backend PII tests 179/179 PASS, schema and the eight placeholders unchanged. **Data Science (owner-supplied):** offline compatibility PASS, 25/25 independent contract expectations PASS; **remaining blockers: production H-01 PENDING, production integration configuration PENDING, privacy-gaps decision/documentation PENDING.** DE-T-050 stays `IN_PROGRESS` until DS production acceptance; counts unchanged: 29 cards; DONE=2, BLOCKED=5, IN_PROGRESS=1 (DE-T-050), TODO=21; P0=9/P1=17/P2=3; 70 edges.
- 2026-12-22: Privacy Disposition Register draft prepared at `data-engineering/docs/PRIVACY_DISPOSITION_REGISTER.md` (local-only, ignored). It records DS-T-014 (LRM/RLM, from `docs/data-science/OCR_PII_FINDINGS.md` on origin/main / PR #103) and DS-15 (unlabeled National ID → `299[PHONE]`, re-verified), with proposed (not approved) dispositions and restrictions; the twelve other reported ids (DS-03, DS-04, DS-05, DS-07, DS-08, DS-09, DS-10, DS-11, DS-16, DS-18, DS-21, DS-22) are recorded with every field `PENDING` because their DS descriptions are not present in the repository. No risk is marked Accepted, no production H-01/integration acceptance is claimed, no code or shared contract was modified. DE-T-050 stays `IN_PROGRESS`.
- 2026-12-22: **DE-T-050 closed `DONE`** on its original DE-only Definition of Done (artifacts/Python tests/handoff; the card's Blocking condition states this does not mean parity or AI enforcement is complete). **PR #96** merged into `main` as `249aeeef476c91e5de2348eff17a18ac9706a25b`; DE, Backend, and DS CI passed; Backend parity 56/56; Backend PII tests 179/179; DS offline compatibility and 25/25 contract expectations passed. **PR #110** merged into `main` as `53e62fb9c6a8d7f46b9b643f817aa7a45a549e1a`, publishing the Privacy Disposition Register (13 DS gaps plus the separate DS-T-014 finding; DS-approved classification 10 Fix Required / 4 Deferred) with final DS approval ("Approve", owner-reported) after the requested corrections. The DS approval is a register-level review approval only: it is not an `Accepted Risk` and not a business-risk acceptance, no `Accepted Risk` was authorized, and every disposition remains `PROPOSED` for its authorized owner. **Not accepted by this closure:** Production H-01 (DS); BE-T-052 production patterns path / Compose configuration and Parity CI Gate (Backend 2); BE-T-031/032 and .NET parity / Master Spec follow-ups (Backend 1); future approved normalization and privacy-coverage changes (DE/DS/Backend). Counts after closure: 29 cards; DONE=3 (DE-T-000, DE-T-072, DE-T-050), BLOCKED=5, IN_PROGRESS=0, TODO=21; P0=9/P1=17/P2=3; 70 dependency edges unchanged.
- 2026-12-24: DE-T-020 completion recorded (published update). **Implementation:** local Source Registry with the 13 Design §5 fields; `REGISTRY_SCHEMA_VERSION = "1.0.0"`; pure fail-closed acceptance gate (`ACCEPTED`/`REJECTED`/`DEFERRED`); 51 new tests; full suite 280 tests OK on Python 3.9.6 and 3.11.18. **Merge:** PR #133 merged into `main` (https://github.com/Ali-Ahmed-Farag/Rasid/pull/133; feature commit `15e4fca6cd5468fd0dd17db0ab7e3c08e0cdf721`, merge commit `ff837ca109d5cc84de8846c2afe7cd8af388f0da`, merge date 2026-12-24); local `main` synchronized with `origin/main`. **Post-merge CI on merge commit:** Data Engineering CI #79 SUCCESS; Data Science CI #62 SUCCESS; Backend CI #263 SUCCESS; Secret Scan SUCCESS. **Scope boundaries:** no real source was accepted or licence-approved by this implementation slice; `ACCEPTED` means submitted evidence is complete in form under local validation rules and does not verify the truth of licence or provenance claims; actual candidate/source/licence verification remains DE-T-021; TD-AI-02 remains open; no shared API, database schema, or approved shared storage path is claimed. DE-FR-001/DE-FR-002 remain NOT_VERIFIED (shared with other tasks, notably DE-T-021); no other task status changed. Counts after this entry: 29 cards; DONE=4 (DE-T-000, DE-T-050, DE-T-072, DE-T-020), BLOCKED=5, IN_PROGRESS=0, TODO=20; 70 dependency edges unchanged.
- 2026-12-24: DE-T-021 evidence review recorded (task → `IN_PROGRESS`; not complete). Primary-source evidence for all six candidates was reviewed read-only (no dataset downloaded, no scrub run, no Registry record created, no source accepted) and documented in the local-only file `data-engineering/docs/DE-T-021-source-review.md` (ignored via `.git/info/exclude`; not published or tracked). Results: AraFacts `DEFERRED` (authors' GitLab version sequence 6,121 → 6,222 → 18,598 across the 5 named sites; dataset licence CC BY-NC 4.0 in the authors' repo, distinct from the paper licence; HF mirror is a 4,672-row subset) — possible KB/test_open direction after version/licence-scope decisions; AFND `DEFERRED` (606,912 articles, 134 anonymized sites, CC BY 4.0, source-level weak supervision, class imbalance) — Baseline-only direction after attribution, quality assessment, split-by-source, and scrub; KB/Test Sets/Prompt Examples not approved for AFND; VERA-ARAB `DEFERRED` (~20,000 tweets, ~13,000 users, 884 claims, user/spatiotemporal metadata; current X redistribution, academic-ID, retention/deletion, and geo restrictions at https://docs.x.com/developer-terms/policy unresolved) — no download/storage proposed meanwhile; ASLC-448 `DEFERRED` (paper-linked V4 vs current V5; TTS described as Microsoft Edge Neural TTS in the paper vs OpenAI TTS API on the V5 page; texts are synthetic constructions with human linguistic validation) — hand-written synthetic text recorded as an `OPEN_QUESTION` under Decision 41, never a real Test Set substitute, not `REJECTED` merely for being synthetic; Matsda2sh `DEFERRED` (3,133 HF records, uploader-declared Apache-2.0, research-only disclaimer, original platform rights/scraping permission unproven, platform site unreachable twice in review; not qualified for test_egy by being Egyptian; TD-DE-02 still blocks test_egy collection); Arabic SMS `DEFERRED` (README 495 vs metadata.yml 494 rows, GPL-3.0 declared, collection origin/consent unproven, high PII risk; no legal conclusion drawn on GPL scope over message content). Registry/Gate findings recorded without code changes: no independent Origin value for hand-written synthetic text (`OTHER` conflates it with unknown origin), `build_eligible` is a single general decision rather than per-purpose, and `original human-written Arabic` needs official clarification for synthetic texts. All six candidates remain unaccepted and `NOT_VERIFIED` as usable sources; DE-FR-001/DE-FR-002 remain NOT_VERIFIED. Counts after this entry: 29 cards; DONE=4, BLOCKED=5, IN_PROGRESS=1 (DE-T-021), TODO=19; 70 dependency edges unchanged. AFND evidence completed (2026-12-24): official Mendeley Data record (V1, published 2022-02-21, DOI 10.17632/67mhx6hhzd.1, 606,912 records, 134 sources, 442 MB archive, dataset licence displayed as CC BY 4.0) and the original research paper (PMC9048144: Misbar source-level classification inherited by articles, weak/distant supervision with acknowledged label errors/noise, distribution credible 207,310/52 sources, not credible 167,233/51, undecided 232,369/31, websites anonymized as `source_N`) are recorded in the local review. Implications recorded: displayed CC BY 4.0 alone does not prove each original publisher granted redistribution rights for its articles; anonymized source IDs leave per-publisher attribution unresolved; labels reflect source classification, not per-article verification; split-by-source is required to study generalization to unseen sources but does not by itself cure weak labels; AFND must not be used in Test Sets. AFND remains `DEFERRED` (Baseline only — pending evidence and approval); DE-T-021 remains `IN_PROGRESS` and no other task status changed. AFND controlled sample audit completed (2026-12-24, with the authors' approval as confirmed by the project owner): official archive SHA-256 `4cc898f134a0b8c714c108fa2ea757c13b029ae97a0c8cc1ce84f4a8e16a2e1b` inspected in memory (no full extraction, no article text recorded, temporary archive deleted after audit); structural scan found exactly 606,912 records across all 134 sources with a uniform {title, text, published date} schema, 0 unreadable files, 0 missing fields, and only 6 empty titles corpus-wide; stratified sample of 1,323 records showed Arabic-dominant script proxy 1,323/1,323, no empty title/text, text lengths 11–19,414 chars (median 1,042), all dates ISO-8601-parseable in 2021, and zero exact/cross-source duplicates inside the sample; PII scrub sample (patterns 1.1.0) passed 1,322 and failed closed on 1, with 67 records carrying redactions (ADDRESS 38, TOKEN 42, PHONE 5 occurrences; sample only). Labels remain inherited weak supervision — no per-article accuracy is claimed — and per-publisher attribution remains unresolved under anonymized `source_N` IDs; AFND stays `DEFERRED` (Baseline only pending) and DE-T-021 stays `IN_PROGRESS`. PII failure investigation (2026-12-24): the single AFND sample failure was reproduced deterministically after re-verifying the archive SHA-256 — `source_114`, sample ordinal 173, per-source index 43, `ScrubFailedError` (`account_labeled`, patterns 1.1.0) from the Partial Redaction Guard (one guarded merged span followed by final punctuation outside the approved delimiter set; no zero-length match, no offset/astral anomaly), classified as legitimate fail-closed behavior to be handled by exclusion (any delimiter-policy change is a shared-contract CHG via DE/Backend/DS owners); details in the local-only review, temporary archive deleted, no PII code/patterns/tests changed. Full-corpus PII eligibility scan (2026-12-24): official archive re-verified (SHA-256 `4cc898f134a0b8c714c108fa2ea757c13b029ae97a0c8cc1ce84f4a8e16a2e1b`), all 606,912 records scrubbed in memory with patterns 1.1.0 unchanged — PASS 606,840; FAIL 72 (0.0119%; Partial Redaction Guard: `id_labeled` 63, `account_labeled` 9; across 29/134 sources, worst source_48 ×18; the `source_114` index-43 failure reproduced); schema/decode errors 0 with exact accounting (pass+fail = 606,912); 36,296 records (5.98%) carried redactions (49,889 occurrences: ADDRESS 23,177, TOKEN 22,755, PHONE 2,161, SECRET 1,067, EMAIL 541, ACCOUNT 173, ID 15, CARD 0). Scan success does not accept the source: the 72 failures stay excluded and attribution/rights/quality remain unresolved, so AFND stays `DEFERRED` and DE-T-021 stays `IN_PROGRESS`; temporary archive deleted, no PII code/patterns/tests changed. AraFacts publisher evidence completed (2026-12-24, read-only, no download): the authors' GitLab repository documents the version sequence 6,121 (22/02/2021) → 6,222 (01/03/2021) → 18,598 (23/06/2024) across Misbar, Verify-sy, Fatabyyano, FactuelAFP, and Maharat-news, with the dataset licence CC BY-NC 4.0 in the repo `LICENSE` (distinct from the paper's CC BY 4.0; original publishers' article rights unproven); the HF mirror (4,672 rows, 3 source values, undocumented subset/version) is not the authors' current release. Per-purpose decisions: KB/Baseline/Prompt Examples/test_open `DEFERRED` pending target-version, NC intended-use, attribution, and scrub evidence; test_egy not allowed (TD-DE-02). AFND evidence preserved unchanged; DE-T-021 remains `IN_PROGRESS`.
- 2026-12-25: DE-T-021 closed `DONE` by owner-approved source selection. **AraFacts is the selected primary Knowledge Base source** at pinned revision `a33b6be24c79b6df9b472ee1bbc57bf9a40b4917`, file `data/train-00000-of-00001-09119bcab074e0b9.parquet`, SHA-256 `01e06be3ca6d28124102c00f36006f00a1870e728a00dd414b5a9189cecded61` (6,222 records; field/component scrub audits and URL provenance validator with 16 tests recorded in the local-only review). **AFND is selected for Baseline use only** (never a Test Set; 606,912 records, 606,840 scrub-passing, 72 excluded fail-closed). Matsda2sh, VERA-ARAB, ASLC-448, and Arabic SMS remain unselected; none is placed in the Knowledge Base or Test Sets. Full DE suite 296 tests OK. Counts after closure: 29 cards; DONE=5 (DE-T-000, DE-T-050, DE-T-072, DE-T-020, DE-T-021), BLOCKED=5, IN_PROGRESS=0, TODO=19; 70 dependency edges unchanged. Matsda2sh primary-platform evidence reviewed (2026-12-24, read-only, no scraping/download): the official platform pages (about-company EN/AR methodology, homepage) repeatedly timed out in this session, so ownership, authorship, copyright/reuse terms, and any scraping/academic permission remain **unverified from the platform itself**; the HF repository (3,133 records; fields `link`/`fakes`/`trues`; created 2023-07-23) contains no separate LICENSE file — Apache-2.0 is card metadata declared by the uploader over files scraped from the platform, with a research-only disclaimer and documented preprocessing needs (duplicates/empty values) — which does not prove rights in the original reports. Per-purpose: KB/Baseline/Prompt Examples/test_open `DEFERRED`; test_egy not allowed (TD-DE-02 mandatory); exact missing permission is an explicit Matsda2sh authorization covering scraping/redistribution for the intended uses. AFND/AraFacts evidence preserved unchanged; Matsda2sh stays `DEFERRED` and DE-T-021 stays `IN_PROGRESS`. VERA-ARAB publisher/X-policy/privacy review completed (2026-12-24, read-only, no supplementary download): PeerJ/PMC paper (10.7717/peerj-cs.2432, CC BY 4.0 for the article only — no separate supplementary-data licence stated) documents ~20,000 Misbar-verified tweets (11,076 fake / 9,008 true), ~13,000 users, 884 claims, 776 possibly-sensitive tweets, and user/spatiotemporal fields; current X Developer Policy (retrieved 2026-12-24) restricts redistribution (IDs generally; academic exception IDs-only with X-written-approval/peer-review ambiguity), requires deletion/modification sync within 24 hours of requests, and prohibits standalone geo-data storage — so the existing XLSX form is not clearly redistributable and rebuilding from IDs would still need an approved use case plus all policy conditions. PII text scrub would not sanitize identifiers/locations/timestamps or grant redistribution rights. Per-purpose: KB/Baseline/Prompt/test_open deferred pending rights/privacy; test_egy not eligible without TD-DE-02. VERA-ARAB stays `DEFERRED`; AFND/AraFacts/Matsda2sh evidence preserved; DE-T-021 stays `IN_PROGRESS`. ASLC-448 publisher evidence completed (2026-12-24, read-only, no download): Mendeley V4 (published 2026-06-01, DOI 10.17632/p384bgyzz3.4) and V5 (2026-07-30, DOI 10.17632/p384bgyzz3.5, latest visible) both display CC BY 4.0 and describe the same 448 conversations / 9 dialects / 23 categories / 5 turns / 18-column schema, while the DAMSE paper (10.7717/peerj-cs.3985) cites V4; texts are synthetic constructions from documented attack patterns with native-speaker validation and initial inter-annotator agreement above 97%, with no evidence in the paper that the text itself was LLM-generated; TTS provenance is a documented discrepancy (paper: Microsoft Edge Neural TTS; both dataset pages: OpenAI TTS API) requiring author clarification, with no claim that the provider changed between versions. Recorded `OPEN_QUESTION` under Decision 41: manual human authorship, LLM generation, or mixed workflow for the 448 texts is unresolved (human validation does not by itself establish authorship method). Per-purpose: KB/test_open deferred (scope mismatch), Baseline/Prompt deferred pending origin + contract approval, test_egy not eligible (TD-DE-02 required; never a real-Test-Set substitute). ASLC-448 stays `DEFERRED`; prior evidence preserved; DE-T-021 stays `IN_PROGRESS`. Arabic SMS original-paper/licence/privacy review completed (2026-12-24, read-only, no dataset download): correction — a root `LICENSE` file **does** exist and is the standard unmodified GPL v3.0 text (35,149 bytes) with **no author-specific copyright notice and no dataset identification**; README/metadata GPL-3.0 declarations are consistent with it, but uploader authority over the underlying SMS content is undocumented and no legal scope conclusion is drawn. The in-repo paper (Abdurrab et al., Imam Abdulrahman bin Faisal University) states messages were collected manually through local phones in Saudi Arabia (~495 incl. phishing/ads/informational/conversational; author-labelled; model preprocessing only) with **no consent or anonymization evidence** in paper/README/metadata. Count discrepancy unresolved locally: README/paper ~495 vs metadata.yml 494 rows vs 719 physical CSV lines on GitHub display (physical lines ≠ logical records; CSV not present locally, so label distribution/missing/duplicates are NOT VERIFIED). Privacy risk is high (real personal communications, banking-phishing themes; PII-free status not claimed). Purposes: KB not suitable; Baseline/Prompt/test_open DEFERRED pending rights/consent/quality; test_egy not eligible (TD-DE-02 mandatory; Saudi collection context ≠ Egyptian representativeness). Arabic SMS stays `DEFERRED`; prior evidence preserved; DE-T-021 stays `IN_PROGRESS`. Final candidate decision matrix consolidated (2026-12-24) in the local-only review §9: all six candidates remain `DEFERRED` overall with **no source ACCEPTED** — AFND (Baseline CONDITIONAL on attribution/quality/split-by-source/excluding its 72 scrub failures; KB/test_open/test_egy NOT_SUITABLE), AraFacts (KB/Baseline/test_open CONDITIONAL on version/NC/rights/attribution/scrub; test_egy NOT_SUITABLE), Matsda2sh (all DEFERRED except test_egy NOT_SUITABLE pending platform authorization + TD-DE-02), VERA-ARAB (Baseline CONDITIONAL on X written basis + metadata minimization; others DEFERRED, test_egy NOT_SUITABLE), ASLC-448 (Baseline CONDITIONAL on authorship/TTS clarification + synthetic-text policy; KB/test_open/test_egy NOT_SUITABLE; not REJECTED merely for being synthetic), Arabic SMS (KB/test_egy NOT_SUITABLE; Baseline/Prompt/test_open DEFERRED pending consent/GPL-scope/PII evidence). Acceptance assessment recorded in the local review: all six candidates were reviewed on every required dimension, missing-rights sources are excluded from all builds (no builds consume them; `build_eligible` false unless ACCEPTED), purpose dispositions are explicit, remaining permissions carry named owners, and no further DE-owned review work is identified — recommendation is that DE-T-021 is closable `DONE` for its documented scope (which certifies deferred dispositions, not source acceptance; DE-FR-001/002 remain NOT_VERIFIED), subject to the owner's separate explicit approval; status unchanged here (`IN_PROGRESS`).
