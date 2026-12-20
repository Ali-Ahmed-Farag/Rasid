# DE → Backend 1 / Backend 2 / DS Handoff — Shared PII Contract (DE-T-050)

**Owner:** Data Engineering
**Deliverable:** DE-T-050 — versioned `patterns.json`, `cases.json`, Python reference implementation, `pii-cases --json`, automated tests.
**Verification date:** 2026-12-20
**Source of truth:** `docs/backend/Rasid-Backend-Master-Spec.md` **v1.2.2** (BD-90..BD-93, §12.1, §15.3) and `docs/backend/Rasid-Backend-Implementation-Reference.md` (PII section), as read from `origin/main` `7fa4419adfa67fdf3cf285d061c4261781c5bf2d` on 2026-12-20.

> **Scope statement (read first).** Everything in this document is DE-owned. The Python reference implementation and its tests describe *this* implementation only. **They do not prove .NET parity, and they do not prove Data Science AI-side enforcement.** Backend 2 owns the .NET/Python parity gate; DS owns H-01 enforcement in `rasid-ai`. Evidence from those tracks is still outstanding and belongs to DE-T-110.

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

- `patternsVersion`: **`1.0.0`**
- `normalization`: exactly `["digits_to_ascii", "strip_diacritics", "strip_tatweel"]` — in that order, no other steps.
- 13 patterns; each pattern object has **only** `id`, `regex`, `replacement`. **There is no `flags` field.**
- Loader is strict: unknown/missing keys, empty `patterns`, duplicate `id`, non-string `version`, and a `replacement` outside the allow-list all fail the load (exit 2).

`cases.json` is a **flat array** of objects with exactly `id`, `input`, `expected`, `patternIds`. Comparison of `actual` with `expected` is **literal** (BD-91). `patternIds` is treated as **metadata for traceability only** — it does not influence which patterns run (see §10, open question 2).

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

**Detection runs on the normalized text; replacement is applied to the ORIGINAL text through a mandatory offset map.** `normalize_with_map()` returns `(normalized, origins)` where `origins[i]` is the original index that produced `normalized[i]`. The map is strictly increasing (digit conversion is 1:1; the other steps only delete). A matched span maps to `origins[start] .. origins[origins_end-1] + 1`, so:

- diacritics/tatweel **inside** a matched span are removed with the span;
- diacritics/tatweel **outside** a matched span are preserved verbatim;
- all original characters outside the selected spans are preserved, including Arabic, emoji and unusual spaces.

Alef unification is **not** a normalization step; it is done inside each regex with `[اأإآ]`.

---

## 5. Overlap policy (BD-90) — exact behaviour implemented

1. Gather **all** matches from **all** patterns on the normalized text.
2. Sort by `start` ascending, then match length **descending**, then pattern-file order.
3. Merge any two matches that share **at least one character**; the merge is **transitive** (A↔B and B↔C ⇒ one span).
4. **Adjacent** spans (end == next start) stay **separate**.
5. The merged span's placeholder is the placeholder of the **first match in that sort order** — there is **no placeholder priority by type**.
6. Map each merged span to original offsets and replace safely in the original input.

Test evidence: `data-engineering/tests/test_engine.py` covers same-start, equal-length tie-break by pattern order, partial overlap, transitive overlap, contained matches, adjacency, separated matches, and placeholder selection.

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
6. **Address redaction is deliberately over-broad** (`[^\n]{5,70}` after an address label) because `$` is forbidden, so the span cannot be bounded by end-of-line. Over-redaction is accepted; it must not be read as precise address parsing.
7. **Label substring over-redaction** is possible in rare English words (`accountability`, `invalid 123456`). Over-redaction is the safe direction; it is recorded here so it is not mistaken for a bug.
8. No Luhn check on card numbers; no IBAN checksum; no national-ID format validation — **the authoritative sources define no such validation contract**, so none was invented.

**Open questions for the owning tracks (not invented by DE):**

| # | Question | Owner |
|---|---|---|
| Q1 | What are the **default paths** for `pii-cases --json [--patterns PATH] [--cases PATH]`? Spec v1.2.2 defines none. This reference uses `data-engineering/contracts/pii/{patterns,cases}.json` relative to CWD. | Backend 1 / 2 (contract), DE to re-align once settled |
| Q2 | What is the **exact semantics of `patternIds`** beyond field existence? The reference treats it as traceability metadata only; `pass` is a literal `actual == expected` per BD-91. Confirm whether Backend 1 must validate that only the listed patterns may fire. | Backend 1 (BD-91 owner) |
| Q3 | **Load strictness**: this reference rejects unknown/empty keys, empty arrays, duplicate ids, and dangling `patternIds` references. Is that the intended strictness for .NET too, or should unknown keys be tolerated? | Backend 1 |

---

## 11. What each track must still do

### Backend 1 (.NET scrubber / `IScrubber`)

- Implement the scrubber in .NET against `patterns.json` with `RegexOptions.NonBacktracking`.
- Reproduce BD-90 exactly: gather → sort (start ↑, length ↓, file order) → transitive merge on shared characters → adjacent spans separate → placeholder of the first match in sort order → map to **original** offsets → replace in the original text.
- Reproduce BD-93: reject zero-length patterns at load (message = pattern id only) and raise `ScrubFailedException` at runtime.
- Verify the `\s` → explicit-class substitution survives the port (§6 note).
- Answer Q1–Q3 above.
- **Evidence still owed:** .NET implementation + its own test results. Not provided by DE.

### Backend 2 (.NET/Python parity CI, root CI)

- Build the parity gate comparing .NET output with `pii-cases --json` output over `cases.json`.
- Pin both sides to `patternsVersion 1.0.0` and fail on drift.
- Keep the root CI/Compose/.env changes in your own track — DE did not touch them.
- **Evidence still owed:** CI run showing .NET == Python over all 40 cases. Not provided by DE.

### Data Science (`rasid-ai`, H-01)

- Enforce fail-closed in-memory scrubbing before any LLM/external-embedding call, using this shared contract.
- A scrub failure must prevent the content from becoming knowledge, test or prompt — no fallback, no logging of raw/pre-scrub text, no stored mapping.
- **Evidence still owed:** AI-side enforcement tests showing the gate fires on scrub failure. Not provided by DE.

---

## 12. What this handoff does **not** claim

- It does **not** claim .NET parity. Backend 2 must produce that evidence.
- It does **not** claim DS AI-side enforcement. DS must produce that evidence.
- It does **not** claim complete PII detection. The pattern set is a bounded, contract-shaped starting point with the explicit gaps in §10.
- The test fixtures are synthetic, reserved-safe strings. They are **not** real personal data, and passing them is **not** proof of real-world coverage.
- It does **not** amend the Team Decisions Register, the Architecture, or any Backend-owned document. Backend documents continue to record `C-DE-01..07` as `B1_PROPOSED_PENDING_TEAM_REVIEW`; the owner-reported team approval for this execution (2026-12-20) is recorded in `data-engineering/docs/task.md` §8 only.
