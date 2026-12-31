# DE → Backend 1 / Backend 2 / DS Handoff — Shared PII Contract (DE-T-050)

**Owner:** Data Engineering
**Deliverable:** DE-T-050 — versioned `patterns.json`, `cases.json`, Python reference implementation, `pii-cases --json`, automated tests.
**Verification date:** 2026-12-20
**Current Backend source:** `docs/backend/Rasid-Backend-Master-Spec.md` **v1.2.6** (current published version verified on 2026-12-31). **PII contract provenance:** the original BD-90..BD-93 rules in §§12.1 and 15.3 were reconciled from v1.2.2; subsequent BD-94..BD-96 changes and approvals are recorded in this handoff and the Team Decisions Register. See also `docs/backend/Rasid-Backend-Implementation-Reference.md` (PII section).

> **Scope statement (read first).** This is a Data Engineering-owned handoff. The Python reference implementation and its tests describe the DE implementation only; they do not, by themselves, prove .NET parity or Data Science AI-side enforcement. PR #208 integrated the BD-96 implementation into `main` at merge commit `06d70daa370dbf083697a2fb002ea1a8c60ef030`; the bounded Backend/DE/DS implementation and CI evidence is recorded in §11.2. These results do **not** close DS-15, broader H-01 or H-05, establish complete PII coverage, approve External Provider activation, or grant Production Readiness. Backend owns .NET parity; DS owns AI-side H-01 enforcement; the remaining cross-track evidence stays tracked under DE-T-110.

---

## 1. Artifact paths (provisional)

| Artifact | Path |
|---|---|
| Patterns | `data-engineering/contracts/pii/patterns.json` |
| Cases | `data-engineering/contracts/pii/cases.json` |
| This handoff | `data-engineering/contracts/pii/HANDOFF.md` |
| Python package | `data-engineering/pii/` (`normalize.py`, `dialect.py`, `loader.py`, `engine.py`, `cli.py`, `__init__.py`, `__main__.py`) |
| CLI launcher | `data-engineering/pii-cases` |
| Tests | `data-engineering/tests/` |

**Provisional-path notice.** The current local DE working path is `data-engineering/contracts/pii/` (this workspace consolidation, 2026-12-20). It was previously recorded as the proposed architectural path `data-platform/contracts/pii/`, provisional pending **TD-AI-02**. **This relocation does not approve or close TD-AI-02**: the final shared repository layout remains subject to TD-AI-02, and no final Docker volume/mount arrangement is defined or invented here. The four DE local documents (`data-engineering/docs/AGENTS.md`, `docs/project.md`, `docs/design.md`, `docs/task.md`) remain local-only and are not part of this handoff.

**CLI default paths are an open question** (see §10): Spec v1.2.2 defines no defaults, so this reference resolves `--patterns`/`--cases` to `data-engineering/contracts/pii/{patterns,cases}.json` **relative to the current working directory**.

---

## 2. Patterns version and schema

- `patternsVersion`: **`1.3.0`** (BD-96 was approved on 2026-12-31 within its defined scope and merged into `main` through PR #208 at merge commit `06d70daa370dbf083697a2fb002ea1a8c60ef030`; `main` was verified at that merge commit in this reconciliation. `1.2.0` remains the historically X-13-approved version for BD-90..95 and is not retroactively changed by BD-96). `cases.json` has no version field by contract (flat array), so the version lives in `patterns.json` only.
- `normalization`: exactly `["digits_to_ascii", "strip_diacritics", "strip_tatweel", "strip_invisible_marks"]` — in that order, no other steps.
- 13 patterns; each pattern object has **only** `id`, `regex`, `replacement`. **There is no `flags` field.**
- Loader is strict: unknown/missing keys, empty `patterns`, duplicate `id`, non-string `version`, and a `replacement` outside the allow-list all fail the load (exit 2).

`cases.json` is a **flat array** of objects with exactly `id`, `input`, `expected`, `patternIds`, plus the optional `expectFailure` boolean (DS-15, BD-96 proposal §11.2; absent means false). Comparison of `actual` with `expected` is **literal** (BD-91); for `expectFailure: true` cases the runner instead requires the canonical scrub failure and ignore `expected` (which stays a string for schema compatibility). `patternIds` is treated as **metadata for traceability only** — it does not influence which patterns run (see §10, open question 2).

---

## 3. Placeholder allow-list (closed, 8 items)

`[EMAIL]` `[PHONE]` `[ID]` `[ACCOUNT]` `[CARD]` `[ADDRESS]` `[TOKEN]` `[SECRET]`

- One placeholder per pattern; no numbering, no mapping, no additional values.
- All eight are exercised by the shipped patterns.
- **Every phone number is redacted in v1** — scammer and victim numbers are not distinguished in the output (case `phone_scammer_and_victim_both_redacted` shows two `[PHONE]` placeholders).

---

## 4. Normalization and offset mapping

1. `digits_to_ascii` — ASCII, Arabic-Indic `U+0660..U+0669`, Persian `U+06F0..U+06F9` only. **Devanagari `U+0966..U+096F` is a known gap and is deliberately not converted** (BD-92).
2. `strip_diacritics` — harakat/tanween/shadda/sukun `U+064B..U+0652` and superscript alef `U+0670`. Letter-forming marks (maddah `U+0653`, hamza above/below `U+0654..U+0655`) are **kept**, because alef/hamza unification belongs to the regex (`[اأإآ]`), not to normalization.
3. `strip_tatweel` — `U+0640`.
4. `strip_invisible_marks` — exactly 22 code points: `U+00AD`, `U+061C`, `U+200B..U+200F`, `U+202A..U+202E`, `U+2060..U+2064`, `U+2066..U+2069`, and `U+FEFF`. This is a closed allow-list; no wider Unicode category is stripped.

**Detection runs on the normalized text; replacement is applied to the ORIGINAL text through a mandatory offset map.** `normalize_with_map()` returns `(normalized, origins)` where `origins[i]` is the original index that produced `normalized[i]`. The map is strictly increasing (digit conversion is 1:1; the other steps only delete). A matched span maps to `origins[start] .. origins[origins_end-1] + 1`, so:

- diacritics/tatweel/invisible marks **inside** a matched span are removed with the span;
- diacritics/tatweel/invisible marks **outside** a matched span are preserved verbatim;
- all original characters outside the selected spans are preserved, including Arabic, emoji and unusual spaces.

Alef unification is **not** a normalization step; it is done inside each regex with `[اأإآ]`.

**UTF-16 semantics (approved 2026-12-20).** .NET strings are UTF-16 and its bounded quantifiers count **UTF-16 code units**, while Python `re` counts code points. The Python reference therefore detects on a UTF-16 **view** of the normalized text: `normalize.to_utf16_view()` re-encodes every astral character (U+10000..U+10FFFF, e.g. an emoji) as a surrogate pair (2 units). Both halves map back to the same original index, so the offset map is non-decreasing and a span ending mid-pair still maps to the whole original character; the output is always rebuilt from the original text. Example: a `token_labeled` value of 127 `a` + 😀 is 129 code units but 128 code points, so it exceeds the `{7,127}` bound and fails closed in both Python and .NET.

**`address_labeled` (approved 2026-12-20):** the value class is `[^\n]*`, i.e. the address runs to the end of the line (or the end of the text). The previous bounded form `[^\n]{5,70}` could leave part of the address in clear.

---

## 5. Overlap policy (BD-90) — exact behaviour implemented

1. Gather **all** matches from **all** patterns on the normalized text.
2. Sort by `start` ascending, then match length **descending**, then pattern-file order.
3. Merge any two matches that share **at least one character**; the merge is **transitive** (A↔B and B↔C ⇒ one span).
4. **Adjacent** spans (end == next start) stay **separate**.
5. The merged span's placeholder is the placeholder of the **first match in that sort order** — there is **no placeholder priority by type**.
6. Map each merged span to original offsets and replace safely in the original input.

Test evidence: `data-engineering/tests/test_engine.py` covers same-start, equal-length tie-break by pattern order, partial overlap, transitive overlap, contained matches, adjacency, separated matches, and placeholder selection.

## 5.1 Partial Redaction Guard (approved 2026-12-20)

The guard runs on the **merged spans after BD-90**, never on an individual match. After merging, the first character directly after the merged span (on the normalized UTF-16 view, i.e. after diacritic/tatweel removal) is inspected:

- an approved delimiter, or the end of the input → success;
- any other character → `ScrubFailedException` (Python reference: `ScrubFailedError`; the CLI exits 2 with empty stdout).

**Approved delimiters:** space, tab, NBSP, newline (`\n` and `\r`), `، . ; : ! ؟ , ?`, end of input. Nothing further away is searched.

**Guarded patterns (fixed scope, 7):** `token_labeled`, `password_labeled`, `session_labeled`, `secret_labeled`, `id_labeled`, `account_labeled`, `card_labeled`.

**Exempt:** `address_labeled`, `email`, every `phone_*`, `token_jwt`.

**Merged-span semantics (exactly implemented, corrected 2026-12-21):** every merged span keeps the **set of guarded pattern ids that contributed to it** (`Span.guard_ids`); a contributor is never dropped when another match extends the span, has the same end, or is contained. If the set is non-empty, the character right after the merged span's end is checked once. The error id is the first guard id alphabetically (deterministic).

> **Why the correction:** the first implementation kept only the id of the guarded match that reached the span end, so an extending exempt match cleared it. Review found a real partial disclosure with the shipped patterns: `"token " + "a"*128 + "@x.com" + "_SECRET9"` returned `[TOKEN]_SECRET9` (the token bound cut the value, the email match extended the span, and the tail stayed visible). With the corrected rule the same input fails closed, while the delimiter variant (`… + " _SECRET9"`) still succeeds with `[TOKEN] _SECRET9`.

**Failure scenarios for the .NET tests (the same scenarios are Python unit tests in `data-engineering/tests/test_partial_redaction.py`, not in `cases.json`):**

| Scenario | Input | Result |
|---|---|---|
| value over bound | `token ` + 129 `a` | scrub failure |
| UTF-16 bound differs | `token ` + 127 `a` + 😀 (129 units) | scrub failure |
| ID over 20 digits | `id 123456789012345678901` | scrub failure |
| card over 19 digits | `card ` + 20 `4` | scrub failure |
| account over 34 chars | `account ` + 35 `A` | scrub failure |
| non-delimiter after guarded span | `tok123z` (guarded `tok[0-9]{3}`) | scrub failure |
| guarded match covered by a larger span | `tok123z` with an overlapping exempt match | success, `[TOKEN]` (span ends at end of input) |
| continuation beyond the merged span | `token ` + 128 `a` + `@x.com` + `_SECRET9` | scrub failure (regression, 2026-12-21) |
| delimiter after the merged span | same + ` _SECRET9` | success, `[TOKEN] _SECRET9` |
| every delimiter after a guarded span | `tok123` + delimiter | success |
| diacritic/tatweel after value | `token abc12345\u064e` | success, `[TOKEN]\u064e` |
| exempt pattern + non-delimiter | `EM123z` (exempt `email`) | success, `[EMAIL]z` |

`.NET parity requirement:` implement the guard on merged spans with the same scope, exceptions, delimiters and UTF-16 counting, and run the scenarios above in .NET tests.

---

## 5.2 Phone Numeric-Fragment Guard (DS-15, implemented in Python; BD-96 proposal §11.2)

The guard runs **after BD-90 merged spans are built**, on the normalized UTF-16 view, and only for spans with a contributing `phone_*` match. Every merged span keeps the set of contributing phone pattern ids (`Span.phone_ids`), OR-preserved across merges exactly like `guard_ids` — contribution survives transitive merges and does not depend on which match supplied the placeholder.

For each phone-contributing merged span, the character immediately **before** `start` and immediately **after** `end` is inspected:

- an ASCII digit (`0`–`9`) that belongs to a **different** phone-contributing merged span → allowed (this is the complete-adjacent-phones case: `0101234567801012345678` → `[PHONE][PHONE]`, unchanged);
- an ASCII digit covered by **no** other phone-contributing span → **fail closed** with the canonical `ScrubFailedError` (deterministic first contributing phone id alphabetically; DS-15 input `29901011234567` must never again produce `299[PHONE]`);
- any non-digit, another span's non-digit boundary, or end/start of input → allowed.

Containment still works exactly as before: a larger labeled match (National ID, card, account) that merges with and fully covers the phone match is checked at the *merged* bounds, so labeled values remain fully redacted (e.g. `الهوية: 29901011234567` → `[ID]`). Unrelated patterns are unaffected, and adjacent spans are never merged merely to satisfy the guard.

**`expectFailure` test semantics (DS-15):** a `cases.json` entry with `"expectFailure": true` passes **only** if the canonical `ScrubFailedError` occurs; the runner reports `actual` as the content-free `scrub_failed: <pattern_id>` string. A successful scrub is a failed case (exit 1 with the scrubbed output shown, as with any wrong expectation); any other exception propagates and fails the run (exit 2) — empty/arbitrary output never counts as the expected failure. Absent `expectFailure` means the historical success expectation, unchanged.

**Known gaps — explicitly NOT solved by this guard** (Backend-identified; do not claim otherwise; each needs its own owner decision, no pattern/normalization change is made here):

- `29912311234567`: no `phone_*` pattern matches at all, so nothing is redacted (guard never engages).
- `299 01011234567`: a space separates the prefix digits; immediate-neighbor detection does not cover it (still yields `299 [PHONE]` today).
- Non-ASCII digits that normalization does not convert (e.g. Devanagari, the BD-92 known gap) remain a gap.

**Parity/DS expectations:** .NET must reproduce this guard on merged spans with the same `phone_*` contribution rule, boundary rule, and canonical failure (error carries the pattern id only). The DS gate must treat the failure as a hard block (no knowledge/prompt/test use, no fallback, no raw logging). PR #208 now contains the BD-96 implementation and integration evidence listed in §11.2; this does not close the broader DS-15, H-01, or H-05 gates, which remain open.

---

## 6. Regex compatibility restrictions (enforced at load)

Every pattern is scanned by `data-engineering/pii/dialect.py` before it is accepted. Rejected constructs:

lookahead / lookbehind of any kind · backreferences (`\1`-`\9`, `\k`) · atomic groups `(?>…)` · possessive quantifiers (`*+`, `++`, `}+`) · conditionals `(?(…)…)` · balancing groups · Python-style named groups `(?P<…>` / .NET `(?<…>` · `\p{…}` / `\P{…}` · `\Z` · `$` (anywhere) · `\b` / `\B` (anywhere) · `\d` `\s` `\w` `\D` `\S` `\W` · `(?#…)` comment groups · any inline flag other than a **bare leading `(?i)`** (a `(?i)` occurring later in the pattern is also rejected).

Fail-closed interpretation (recorded as a DE decision for this reference): `$`, `\b`, `\B`, `\D`, `\S`, `\W` and `\P{…}` are rejected **everywhere**, not only in multiline contexts, because case inputs contain multiline text.

Error messages carry the **pattern id and the construct category only** — never the regex text, never input/output text (BD-91, BD-93).

**Portability note for Backend 1:** label separators are written as explicit classes (`[ \t\u00a0]`, `[ \t\u00a0_]`) rather than `\s`, because Python `re` and .NET disagree on what `\s` matches for Unicode whitespace (e.g. NBSP). Keep this substitution when porting; do not "simplify" back to `\s`.

---

## 7. Zero-length behaviour (BD-93)

- **At load:** `compiled.search("")` is probed for every pattern; any pattern that can match the empty string fails the load. The failure message contains the **pattern id only** (`ZeroLengthPatternError`, CLI exit 2, empty stdout).
- **At runtime:** a zero-length match raises `ScrubFailedError` (the Python equivalent of `ScrubFailedException`) and aborts — **never** a partial or silent redaction.

---

## 8. Running the CLI (BD-91)

```bash
# from the repository root
python data-engineering/pii-cases --json
python data-engineering/pii-cases --json --patterns PATH --cases PATH
```

- `--json` is **mandatory** (it is not optional in the command syntax).
- `--patterns=` / `--cases=` (equals form) is also accepted.
- stdout with `--json`: exactly one JSON object, nothing before or after:
  `{ "patternsVersion", "total", "passed", "failed", "results": [ { "id", "actual", "pass" } ] }`
  in **`cases.json` order**, printed **in full also when cases fail** (exit 1).
- `pass` is the literal comparison `actual == expected`.
- stderr: diagnostics **without input or output text**; empty on success and on failed cases.
- Exit codes: **0** all cases pass · **1** at least one case fails · **2** usage/file/JSON/schema error with **stdout empty**.

---

## 9. Python, dependencies and test results

- **Python 3.11+** (verified on Python 3.11.9 and on 3.13.14 during this execution).
- **Standard library only** — no third-party packages, no network, no API keys, no Docker, deterministic.
- Run the tests:

```bash
python -m unittest discover -s data-engineering/tests
```

**Result on 2026-12-20 (Python 3.13.14): `Ran 180 tests … OK` — 180 passed, 0 failed, 0 errors, 0 skipped (≈5.4 s).**

**Python 3.11.9 verification (2026-12-20, independent re-run): `Ran 186 tests … OK` — 186 passed, 0 failed, 0 errors, 0 skipped (the original 180 plus 6 dialect-hardening regression tests); `py -3.11 data-engineering/pii-cases --json` → exit code 0, `patternsVersion=1.0.0 total=40 passed=40 failed=0`, stderr empty.**

**Result of the CLI against the shipped `cases.json` (Python 3.13.14): exit code 0, `total=40 passed=40 failed=0`, `patternsVersion=1.0.0`, stderr empty.**

**Result on 2026-12-21 after the Partial Redaction Guard / UTF-16 / address update (Python 3.11.9): `Ran 222 tests … OK` (0 skipped; 215 before the guard-contributor fix); `pii-cases --json` → exit 0, `total=51 passed=51 failed=0`, `patternsVersion=1.0.0` (unchanged, see Q4), stderr empty; compileall exit 0.** The earlier 180/186-test and 40-case results above are kept as historical records.

**Result on 2026-12-21 for v1.1.0 (final update: `patternsVersion` 1.1.0, Arabic National ID labels; Python 3.11.9): `Ran 229 tests … OK` (0 skipped); `pii-cases --json` → exit 0, `total=56 passed=56 failed=0`, `patternsVersion=1.1.0`, stderr empty; compileall exit 0.**

**Delivery status (2026-12-20):** The Gitleaks secret-scan initially flagged a synthetic test-fixture value in `cases.json` (not a real credential). The fixture value was replaced, the branch history was rewritten while preserving all 10 commits, and the secret-scan then passed. The pre-rewrite history is retained only in the local backup branch `backup/de-t-050-before-gitleaks-fix`, which was not pushed. PR #87 merged into `main` on 2026-12-20 (merge commit `23167d091af76e6014a42be735d8586ccb188e61`; final branch HEAD `67c4e27257e00adb31794f7eb159a9322111f40d`; 17 files added, 0 deletions; `secret-scan` and `backend-build-test` checks passed). Owner-reported: the handoff message was sent on 2026-12-20 to Backend 1, Backend 2, and Data Science via the team group; recipient acknowledgements and technical reviews remain pending (owner-reported, not independently verified by DE).

Measured worst-case scrub times on the development machine (adversarial inputs, 5 s test bound): 10 000 chars without PII 0.20 s; 10 000-char email-shaped input 0.05 s; 10 000 separators after a label < 0.01 s; 5 000 digits 0.06 s. No exponential blow-up: no shipped pattern quantifies a group with an unbounded `*`/`+` (static guard in `test_redos.py`).

Coverage: the 22 required test areas are covered by `test_normalize.py` (order, digit scripts, Devanagari gap, offset map), `test_loader.py` (schema, placeholders, normalization validation, dialect, zero-length, malformed/missing files), `test_engine.py` (sort order, merge, adjacency, placeholder selection, original-text replacement, runtime fail-closed), `test_cli.py` (exit 0/1/2, JSON shape, ordering, leak checks) and `test_redos.py` (static guard + adversarial timings), plus `test_contract_files.py` (shipped artifacts end-to-end).

---

## 10. Known gaps, limitations and open questions

**Known false negatives / limitations (all are in `cases.json` as explicit cases):**

1. **Devanagari digits** are not converted — a Devanagari phone number is not detected (`phone_devanagari_known_gap`). BD-92.
2. **Email with non-ASCII local part** (`مستخدم@مثال.com`) is not detected (`email_unicode_local_known_gap`).
3. **Phone numbers containing parentheses or other separators** (`+20 (10) 1234 5678`) are not detected (`phone_parentheses_known_gap`); the contract does not define a phone format, so no separator beyond space/hyphen is guessed.
4. **Passport/ID values containing letters** are not detected by `id_labeled` — the value class is digits-only `[0-9]{6,20}`. This is a deliberate trade-off: an alphanumeric value would make bare `id` swallow ordinary English words (`identify`, `invalid`, …). Record as an open format assumption.
5. **Unlabeled PII is not detected** (no category detection without a label for ID/account/card/token/password/session/address). Only email and phone numbers are detected without a label. This is a detection-quality limitation, not a contract violation — **do not read it as complete PII coverage**.
6. **Address redaction is deliberately over-broad** (`[^\n]*` after an address label, i.e. to the end of the line; approved 2026-12-20) because `$` is forbidden. Over-redaction is accepted; it must not be read as precise address parsing.
7. **Label substring over-redaction** is possible in rare English words (`accountability`, `invalid 123456`). Over-redaction is the safe direction; it is recorded here so it is not mistaken for a bug.
8. No Luhn check on card numbers; no IBAN checksum; no national-ID format validation — **the authoritative sources define no such validation contract**, so none was invented.
9. **DS14 (Egyptian National ID, labeled):** fixed in v1.1.0 — `id_labeled` now accepts `الرقم القومي` and `رقم قومي` (with the same supported word separators). The value is redacted fully as `[ID]`, including when a `phone_*` pattern also matches a prefix, and no digit of the value remains in the output. Non-delimiter continuation after the value still fails closed through the guard.
10. **DS15 (unlabeled National ID):** not detected in v1 and deliberately not added. `29901011234567` currently yields `299[PHONE]`: only `phone_eg_local` matches (the 11-digit tail from `01`), leaving the leading `299` visible. This follows from limitation 5 (no unlabeled ID detection); it is recorded as a known gap, not a contract violation. A labeled ID is fully redacted.

**Enhancement candidates (explicitly excluded from v1, not approved):** parenthesised/dotted phone formats · Unicode email local parts · OTP / Arabic verification codes · CVV / PIN · unlabeled bank-card detection · passport detection · Unicode invisible characters outside the BD-95 allow-list · multiline OCR handling · indexed placeholders.

**Open questions for the owning tracks (not invented by DE):**

| # | Question | Owner |
|---|---|---|
| Q1 | What are the **default paths** for `pii-cases --json [--patterns PATH] [--cases PATH]`? Spec v1.2.2 defines none. This reference uses `data-engineering/contracts/pii/{patterns,cases}.json` relative to CWD. | Backend 1 / 2 (contract), DE to re-align once settled |
| Q2 | What is the **exact semantics of `patternIds`** beyond field existence? The reference treats it as traceability metadata only; `pass` is a literal `actual == expected` per BD-91. Confirm whether Backend 1 must validate that only the listed patterns may fire. | Backend 1 (BD-91 owner) |
| Q3 | **Load strictness**: this reference rejects unknown/empty keys, empty arrays, duplicate ids, and dangling `patternIds` references. Is that the intended strictness for .NET too, or should unknown keys be tolerated? | Backend 1 |
| Q4 | **RESOLVED 2026-12-21; historical**: the owner approved `patternsVersion = 1.1.0` for the v1.1.0 update. This is superseded by the BD-95 proposal for `1.2.0`; Backend must update its pinned expectations in its own track. | Backend 1 |

---

## 11. Track responsibilities and current evidence

### Backend 1 (.NET scrubber / `IScrubber`)

- Implement the scrubber in .NET against `patterns.json` with `RegexOptions.NonBacktracking`.
- Reproduce BD-90 exactly: gather → sort (start ↑, length ↓, file order) → transitive merge on shared characters → adjacent spans separate → placeholder of the first match in sort order → map to **original** offsets → replace in the original text.
- Reproduce BD-93: reject zero-length patterns at load (message = pattern id only) and raise `ScrubFailedException` at runtime.
- Verify the `\s` → explicit-class substitution survives the port (§6 note).
- Answer Q1–Q3 above.
- **Implementation/evidence:** the Backend .NET scrubber and parity changes were integrated by PR #208 and are on `main`. Backend CI `52894134160` completed SUCCESS on merge commit `06d70daa...`, including `Test`, `PII parity (.NET vs Python)`, `Vulnerable packages`, `docker-build`, and `secret-scan`. This is Backend-owned implementation/evidence, not DE implementation; the detailed pre-merge and post-merge run identities remain in §11.2.

### Backend 2 (.NET/Python parity CI, root CI)

- Build the parity gate comparing .NET output with `pii-cases --json` output over `cases.json`.
- **Integrated status:** both sides are pinned to `patternsVersion 1.3.0` on `main` through PR #208 merge commit `06d70daa370dbf083697a2fb002ea1a8c60ef030`; parity CI passed on that merge commit. Keep this gate version-pinned and fail on drift.
- Update .NET normalization validation to the exact four-step order, including `strip_invisible_marks` after `strip_tatweel`.
- Keep the root CI/Compose/.env changes in your own track — DE did not touch them.
- **Parity evidence:** the final PR-head Backend CI run `52892225123` and post-merge run `52894134160` both report the `PII parity (.NET vs Python)` step as successful. The post-merge Backend workflow `52894134160` has now completed successfully; DE did not implement the .NET runner.

### Data Science (`rasid-ai`, H-01)

- **Integration status:** PR #208 integrated the DS-side BD-96 version update and exact-version enforcement for the shared PII contract into `main` at `1.3.0`. This bounded integration does not grant broader H-01 or Production Readiness approval.
- Enforce fail-closed in-memory scrubbing before any LLM/external-embedding call, using this shared contract.
- A scrub failure must prevent the content from becoming knowledge, test or prompt — no fallback, no logging of raw/pre-scrub text, no stored mapping.
- **DS integration evidence:** final PR-head Data Science CI run `52892225093` and post-merge run `52894134229` both succeeded. Separately reported manual evidence: Full Regression `1171 PASS / 13 ONNX Skipped`, Shared PII `69/69 PASS`, Real OCR Integration `10/10 PASS`, and DS-15 Text/Link/Image fail-closed integration `PASS`. These are bounded BD-96 integration results; DS-15, H-01, and H-05 remain open as broader gates.

---

## 11.1 BD-95 / CHG proposal (2026-12-26)

- DE technical review: **recommended for acceptance**, with the exact allow-list and offset-map boundary semantics described above. Normalization is detection-only; output is rebuilt from the original text.
- Proposed shared version: `1.2.0`; cases: 68 synthetic fixtures (the 56-case v1.1.0 baseline plus 12 bilingual BD-95 regressions).
- **Formal approval gate:** the current Team Decisions Register lists X-13 as open and scopes it to C-DE-01..07 and BD-90..94. X-13 must explicitly include BD-95 / this CHG before the change is considered formally approved. This handoff does not grant team approval.
- Python/.NET parity and DS integration remain pending; H-01 and DS-T-014 remain open until their owners verify them.

## 11.2 BD-96 / CHG — Phone Numeric-Fragment Guard, `expectFailure`, and `patternsVersion 1.3.0` (APPROVED 2026-12-31, defined scope only)

- **What changes:** engine semantics, not regexes. The Phone Numeric-Fragment Guard (§5.2) makes fragment inputs that previously returned partially redacted output (e.g. `299[PHONE]`) fail closed with the canonical scrub failure, even though every regex/placeholder is unchanged. Because outputs change for those inputs, this is a behavior-affecting contract change under C-DE-07 (any change bumps `version`); `1.3.0` (minor) is proposed because the schema/placeholders/patterns are unchanged and the only contract extension (`expectFailure`, optional bool) is backward-compatible for successful cases, while the guard itself is a fail-closed tightening within the same major contract.
- **Cases:** 69 synthetic fixtures (68-case baseline + `phone_numeric_fragment_ds15` with `"expectFailure": true`, `expected: ""`). `expectFailure` must be a real boolean; failure cases pass only on the canonical `ScrubFailedError`; Backend loaders that enforce exact case keys must accept the new optional key (documented migration point — DE does not implement the .NET runner).
- **Python/.NET parity required:** the .NET scrubber must reproduce §5.2 exactly (phone contribution OR-preserved through BD-90 merges, both-boundary ASCII-digit check with the adjacent-complete-phone exception, canonical failure with pattern id only), and the .NET case runner must implement the `expectFailure` semantics in §5.2; Backend 2 parity CI must pin both sides to `1.3.0` and fail on drift.
- **Required DS Gate fail-closed behavior:** any scrub failure (including DS-15 fragments) blocks before LLM/external embeddings; no fallback, no raw/pre-scrub content in logs/traces, no stored mapping.
- **Compatibility/migration:** successful-case outputs are unchanged (`1.2.0` cases still pass verbatim under `1.3.0` executables); only fragment inputs change from partial output to failure. DS allow-list/exact-version checks move `1.2.0 → 1.3.0` with their integration commits (DS integration in PR #208 HEAD `d3d6d00…`).
- **Approval status (recorded 2026-12-31 in the Team Decisions Register, BD-96 entry):** Backend — formal GitHub `APPROVED` review by `mohamedeltramsy71-dev` (2026-12-30) on PR #208 HEAD `d3d6d004ddc3174f433853a6e2d7bb3da652bad8`; Data Science — explicit team approval confirmed by the project owner (no individual reviewer name or GitHub review permalink is claimed); Data Engineering — explicit approval by the project owner/DE owner on 2026-12-31 (no separate GitHub review is claimed). **BD-96 is approved within its defined scope above** (`patternsVersion 1.3.0`). X-13 remains scoped to BD-90..95 at `1.2.0` and is not retroactively expanded. **PR #208 merge status:** PR #208 (https://github.com/Ali-Ahmed-Farag/Rasid/pull/208) was closed and merged on `2026-12-31T03:28:55Z` into `main` through merge commit `06d70daa370dbf083697a2fb002ea1a8c60ef030`; its first parent was pre-merge `main` `11c455544ae083d38b2321bd9101afaa2a9563ef`, and its second parent was final PR HEAD `aa09dcae0673289d51fe460355c9c6d90f4c953b`. The merge tree is `c7d08d2ec035a85c8faf9d6d7e60f84fa7478f63`, and `main` was verified at the merge commit. Thus `patternsVersion 1.3.0` is now in `main`; no deployment is implied. **CI evidence:** the earlier runs `52738790620` / `52738790474` / `52738790516` were successful on intermediate PR HEAD `d3d6d004ddc3174f433853a6e2d7bb3da652bad8`; final PR HEAD `aa09dcae0673289d51fe460355c9c6d90f4c953b` had successful Backend `52892225123`, DE `52892225150`, and DS `52892225093` runs. On the merge commit, DE `52894134104` and DS `52894134229` completed successfully; Backend `52894134160` completed successfully, including `Test`, `PII parity (.NET vs Python)`, `Vulnerable packages`, `docker-build`, and `secret-scan`. DE Trend SQL integration steps were `SKIPPED` by path filtering, not executed.
- **Known limitations carried forward** (not solved by BD-96, each needs its own owner decision): `29912311234567` (no phone match), `299 01011234567` (separated prefix), Devanagari/non-converted digits (BD-92 gap). No National-ID pattern or normalization change is proposed here.

## 12. What this handoff does **not** claim

- BD-96 .NET/Python parity is supported by the successful PII parity step in final PR-head Backend CI run `52892225123` and post-merge run `52894134160`. The post-merge Backend workflow `52894134160` subsequently completed successfully, including its `Vulnerable packages` step.
- The BD-96-specific DS fail-closed integration evidence is recorded in §11.2. It does not close the wider DS-15, H-01, or H-05 gates.
- It does **not** claim complete PII detection. The pattern set is a bounded, contract-shaped starting point with the explicit gaps in §10.
- The test fixtures are synthetic, reserved-safe strings. They are **not** real personal data, and passing them is **not** proof of real-world coverage.
- It does **not** amend the Team Decisions Register, the Architecture, or any Backend-owned document. Backend documents continue to record `C-DE-01..07` as `B1_PROPOSED_PENDING_TEAM_REVIEW`; the owner-reported team approval for this execution (2026-12-20) is recorded in `data-engineering/docs/task.md` §8 only.
