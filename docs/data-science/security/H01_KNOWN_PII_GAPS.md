# H-01 — Known PII Gaps and Privacy Acceptance

Date: 2026-12-27
Owner: Amr Nabil
Track: Data Science
Service: rasid-ai
Related PR: #163
Shared PII patternsVersion: 1.2.0
Status: Pending formal H-01 acceptance

## 1. Purpose

This document consolidates existing shared PII limitations
and unresolved Data Science privacy boundaries for
cross-track review.

It does not introduce new PII patterns, approve residual
privacy risks, or establish production readiness.

## 2. Authoritative DE limitations

The following section is reproduced from the existing
Data Engineering PII handoff to preserve its exact scope.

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

## 3. Data Science privacy disposition

The existing PRIVACY_DISPOSITION_REGISTER.md remains
the authoritative Data Science disposition register.

Its proposed dispositions must not be interpreted as
approved risk acceptance.

# Privacy Disposition Register (Draft)

> **REVIEW COPY for Data Science review.** This is a tracked review copy of the local-only register `data-engineering/docs/PRIVACY_DISPOSITION_REGISTER.md`; the source register is unchanged and remains local-only.
>
> - All dispositions remain **`PROPOSED`** unless explicitly approved.
> - This document **does not constitute Production H-01 acceptance**.
> - This document **does not authorize external processing** of affected content.

**Status:** DRAFT / `PROPOSED` — no disposition in this file is approved.
**Date:** 2026-12-22
**Owner of this draft:** Data Engineering (document only; dispositions belong to the authorized owners below).
**Local-only:** excluded from Git via `.git/info/exclude`; not a shared contract or an approval.

## 1. Rules applied

1. Data Science recommendations are **proposals**, not final dispositions; each entry keeps DS's recommendation in its own field.
2. `Accepted Risk` is never recorded without explicit approval from the authorized owner; nothing here is `APPROVED`, `IMPLEMENTED`, or `VERIFIED`.
3. The 13 reported items are **not** assumed to be v1.1.0 contract defects; the contract position is stated per entry.
4. v1.1.0 contract requirements are distinguished from optional privacy-coverage enhancements.
5. DS-T-014 (LRM/RLM) is kept separate from DS-21; they are **not** assumed to be the same issue.
6. Production H-01 and Runtime Integration acceptance are **not** claimed.
7. A proposed deferral always carries restrictions; every entry states them.
8. Unknown owners, approvals, and evidence are `PENDING`; nothing is invented.

**DS overall recommendation (recorded as a recommendation, not a disposition):** DS recommends remediation before external processing of affected content for the phone, email, sensitive-identifier, OTP/PIN/CVV, and Unicode/OCR bypass gaps; some coverage may be deferred only with an approved detection policy and operational restrictions.

## 2. Evidence

- DS response supplied 2026-12-22 (authoritative input for the entries below).
- `docs/data-science/security/OCR_PII_FINDINGS.md` (origin/main; PR #103 `f605775`).
- Local re-verification 2026-12-22 on the DE reference (Python 3.11.9, `patternsVersion 1.1.0`) recorded the Actual values in this register; DS review identified documented differences (DS-18 reproduction input, DS-16 expected behavior) that are reconciled in this revision. DS confirmed Offline Compatibility, Shared Cases, and Contract Expectations need not be rerun.
- `data-engineering/contracts/pii/HANDOFF.md` §10 (known gaps); `docs/Rasid-Team-Decisions-Register.md` TD-SP-01 / TD-DS-03.
- **Required approver for every entry:** `PENDING` — the H-01 / TD-SP-01 authorization for patterns and dispositions is not recorded in the repository.

## 3. Summary

| ID | Topic | DS recommendation | Proposed disposition | Status |
|---|---|---|---|---|
| DS-03 | Parenthesised phone | DE phone pattern coverage | Fix Required | `PROPOSED` |
| DS-04 | Hyphenated phone | Additional phone coverage | Fix Required | `PROPOSED` |
| DS-05 | Dotted phone | Additional phone coverage | Fix Required | `PROPOSED` |
| DS-07 | Unicode email local part | DE email pattern coverage | Fix Required | `PROPOSED` |
| DS-08 | OTP | OTP coverage | Fix Required | `PROPOSED` |
| DS-09 | Arabic verification code | Arabic verification-code coverage | Fix Required | `PROPOSED` |
| DS-10 | CVV | CVV coverage | Fix Required | `PROPOSED` |
| DS-11 | PIN | PIN coverage | Fix Required | `PROPOSED` |
| DS-15 | Unlabeled National ID | DE detection/overlap policy with DS | Deferred | `PROPOSED` |
| DS-16 | Passport with letter | DE identifier pattern coverage | Fix Required | `PROPOSED` |
| DS-18 | Unlabeled card | Payment-card detection policy | Deferred | `PROPOSED` |
| DS-21 | Zero-width in phone | Shared normalization policy | Fix Required | `PROPOSED` |
| DS-22 | OCR line break in phone | OCR-aware detection or approved preprocessing | Deferred | `PROPOSED` |
| DS-T-014 | LRM/RLM marks | Shared normalization + parity review | Deferred | `PROPOSED` |

**DS review classification:** 10 findings Fix Required; 4 findings Deferred. DS has agreed to this classification in principle; final DS approval is `PENDING` until these corrections are reviewed.

## 4. Entries

Common fields for DS-03..DS-22 unless stated otherwise:
- **Proposed owner(s):** DE (patterns/normalization artifact) · Backend 1 (parity) · DS (H-01 gate acceptance) — proposal only.
- **Required approver:** `PENDING`.
- **Decision status:** `PROPOSED`.
- **Contract position:** not required by the v1.1.0 contract unless noted; these are coverage gaps that DS recommends remediating before external processing.
- **Interim restriction (all entries):** affected content must not reach any External Processing boundary (External LLM, External Embeddings, Fact Check, or any other) until the gap is fixed or an authorized acceptance/policy exists; the H-01 scrub remains mandatory and fail-closed, and successful PII Gate execution alone does not prove complete detection.
- **Evidence:** DS response 2026-12-22; local re-execution 2026-12-22 on Python 3.11.9 / `patternsVersion 1.1.0`; DS review corrections reconciled in this revision; final DS approval `PENDING`.

### DS-03 — Parenthesised phone
- **Reproduction input:** `اتصل على +20 (10) 1234 5678`
- **Actual:** unchanged (verified locally) · **Expected:** `اتصل على [PHONE]`
- **DS recommendation:** DE phone pattern coverage.
- **Proposed disposition:** Fix Required (phone format coverage). Documented known gap in HANDOFF §10 item 3.
- **Required restrictions:** none specific beyond the interim restriction.

### DS-04 — Hyphenated phone
- **Reproduction input:** `اتصل على 010-1234-5678`
- **Actual:** unchanged (verified locally) · **Expected:** `اتصل على [PHONE]`
- **DS recommendation:** additional phone coverage.
- **Proposed disposition:** Fix Required.
- **Required restrictions:** none specific beyond the interim restriction.

### DS-05 — Dotted phone
- **Reproduction input:** `اتصل على 010.1234.5678`
- **Actual:** unchanged (verified locally) · **Expected:** `اتصل على [PHONE]`
- **DS recommendation:** additional phone coverage.
- **Proposed disposition:** Fix Required.
- **Required restrictions:** none specific beyond the interim restriction.

### DS-07 — Unicode email local part
- **Reproduction input:** `البريد مستخدم@مثال.com`
- **Actual:** unchanged (verified locally) · **Expected:** `البريد [EMAIL]`
- **DS recommendation:** DE email pattern coverage.
- **Proposed disposition:** Fix Required. Documented known gap in HANDOFF §10 item 2.
- **Required restrictions:** none specific beyond the interim restriction.

### DS-08 — OTP
- **Reproduction input:** `كود التحقق OTP: 123456`
- **Actual:** unchanged (verified locally) · **Expected:** `كود التحقق OTP: [SECRET]`
- **DS recommendation:** OTP coverage.
- **Proposed disposition:** Fix Required (`[SECRET]`). Listed as an enhancement candidate in HANDOFF §10.
- **Required restrictions:** none specific beyond the interim restriction.

### DS-09 — Arabic verification code
- **Reproduction input:** `رمز التأكيد ١٢٣٤٥٦`
- **Actual:** unchanged (verified locally) · **Expected:** `رمز التأكيد [SECRET]`
- **DS recommendation:** Arabic verification-code coverage.
- **Proposed disposition:** Fix Required (`[SECRET]`).
- **Required restrictions:** none specific beyond the interim restriction.

### DS-10 — CVV
- **Reproduction input:** `CVV: 123`
- **Actual:** unchanged (verified locally) · **Expected:** `CVV: [SECRET]`
- **DS recommendation:** CVV coverage.
- **Proposed disposition:** Fix Required (`[SECRET]`).
- **Required restrictions:** none specific beyond the interim restriction.

### DS-11 — PIN
- **Reproduction input:** `PIN: 1234`
- **Actual:** unchanged (verified locally) · **Expected:** `PIN: [SECRET]`
- **DS recommendation:** PIN coverage.
- **Proposed disposition:** Fix Required (`[SECRET]`).
- **Required restrictions:** none specific beyond the interim restriction.

### DS-15 — Unlabeled National ID
- **Reproduction input:** `29901011234567`
- **Actual:** `299[PHONE]` (verified locally) · **Expected:** `[ID]` when reliably identifiable; otherwise block external processing (DS).
- **DS recommendation:** DE detection and overlap policy with DS.
- **Proposed disposition:** Deferred pending an approved detection policy. Contract: unlabeled ID detection is not required in v1 (HANDOFF §10 item 5).
- **Required restrictions:** prevent potentially sensitive numbers from passing to any External Processing boundary (External LLM, External Embeddings, Fact Check, or any other) before Partial Redaction; block content containing unlabeled long digit sequences until the policy is approved; expanding patterns needs a new approved decision.

### DS-16 — Passport with letter
- **Reproduction input:** `Passport: A12345678`
- **Actual:** unchanged (verified locally)
- **Expected (original DS review):** `[ID]`
- **Proposed enhanced behavior:** `Passport: [ID]` — distinct from, and not presented as, the original review expectation.
- **DS recommendation:** DE identifier pattern coverage.
- **Proposed disposition:** Fix Required. Documented limitation (HANDOFF §10 item 4: letters in ID values).
- **Required restrictions:** none specific beyond the interim restriction.

### DS-18 — Unlabeled bank card
- **Reproduction input (primary, original DS case):** `4111111111111111`
- **Additional reproduction input:** `4111 1111 1111 1111` (spaced variant; kept as a separate case, not a replacement for the primary case).
- **Actual:** unchanged for both inputs (verified locally) · **Expected:** `[CARD]` when approved detection conditions are met (DS).
- **DS recommendation:** payment-card detection policy.
- **Proposed disposition:** Deferred pending an approved card-detection policy (Luhn and format conditions). Contract: unlabeled card detection is not required in v1.
- **Required restrictions:** block content containing unlabeled payment-card numbers, both contiguous (`4111111111111111`) and separated (`4111 1111 1111 1111`), from every External Processing boundary (External LLM, External Embeddings, Fact Check, or any other) until the policy is approved.

### DS-21 — Zero-width character inside an Egyptian phone
- **Reproduction input (DS-supplied, authoritative):** `اتصل على 010​12345678` — embedded character: U+200B (ZERO WIDTH SPACE); Python representation: `اتصل على 010\u200b12345678`.
- **Actual:** phone remains unredacted under Python Reference v1.1.0 (DS-supplied evidence). · **Expected:** `اتصل على [PHONE]`
- **DS recommendation:** shared normalization policy.
- **Proposed disposition:** Fix Required (normalization policy via a new approved decision). Related to, but **not assumed identical to**, DS-T-014.
- **Required restrictions:** none specific beyond the interim restriction.

### DS-22 — OCR line break inside a phone
- **Reproduction input:** `OCR: 01012\n345678`
- **Actual:** unchanged (verified locally) · **Expected:** `OCR: [PHONE]`
- **DS recommendation:** OCR-aware detection or approved preprocessing.
- **Proposed disposition:** Deferred pending an approved OCR preprocessing policy (multiline OCR handling is an excluded v1.1.0 enhancement).
- **Required restrictions:** prevent sensitive content split across multiple lines from reaching any External Processing boundary (External LLM, External Embeddings, Fact Check, or any other) until the policy is approved; raw OCR kept separate.

## 5. Separate finding: DS-T-014 (LRM/RLM)

Kept separate from DS-21; any relationship is `PENDING`.

- **Description:** Tesseract can emit U+200E (LRM) / U+200F (RLM) in mixed Arabic/English OCR output; BD-92 normalization does not remove them.
- **Reproduction inputs and results (verified 2026-12-22 against the Python Reference v1.1.0):**

| Input | Actual | Expected |
|---|---|---|
| `01012\u200e345678` | Unchanged | `[PHONE]` |
| `01012\u200f345678` | Unchanged | `[PHONE]` |
| `user\u200e@example.com` | Unchanged | `[EMAIL]` |
| `user\u200f@example.com` | Unchanged | `[EMAIL]` |

- **Confirmation and production occurrence:** the issue is confirmed in the Python Reference (the four cases above remain unredacted). Local OCR can produce LRM/RLM in mixed Arabic/English text, but their occurrence specifically inside phone numbers or email addresses in production **has not yet been demonstrated** (DS).
- **DS recommendation:** coordinate normalization policy with DE and Backend; add shared regression cases; verify Python/.NET parity; preserve raw OCR separately from processing text; verify H-01 before enabling external OCR-derived processing.
- **Proposed disposition:** Deferred for v1.x (zero-width normalization is an explicitly excluded v1.1.0 enhancement); the policy change needs an approved decision.
- **Proposed owner(s):** DE (normalization policy) · Backend 1 (parity) · DS (OCR source/H-01) — proposal only.
- **Required restrictions:** keep affected content local until safe processing is demonstrated and approved; raw OCR preserved separately and never sent to external processing; OCR-derived text with bidi marks must not reach any External Processing boundary (External LLM, External Embeddings, Fact Check, or any other) until the H-01 scrub is verified to remove the PII; fixtures stay synthetic.
- **Required approver:** `PENDING`.
- **Evidence:** `docs/data-science/security/OCR_PII_FINDINGS.md`; PR #103; local re-verification above.
- **Decision status:** `PROPOSED`.
- **Review needed (follow-up):** normalization policy and Python/.NET parity review by DE + DS + Backend; `PENDING`.

## 6. Unresolved approvals

- Every disposition above: `PENDING` (no authorized approval recorded).
- The H-01 / TD-SP-01 pattern-and-disposition authorization: `PENDING`.
- Production H-01 and Runtime Integration acceptance: `PENDING` (outside this register's authority).
- DS-T-014 production occurrence evidence: `PENDING`.
- Final DS approval of the register classification and corrections: `PENDING`.

## 7. Verification

- 14 findings present: 10 Fix Required, 4 Deferred (DS agreed to this classification in principle; final DS approval `PENDING`).
- Local re-execution on Python 3.11.9 / `patternsVersion 1.1.0` is recorded in the entries; DS review identified documented differences (DS-18 reproduction input, DS-16 expected behavior) that are reconciled here. Offline Compatibility, Shared Cases, and Contract Expectations were not rerun, per DS confirmation.
- No `Accepted Risk`, `APPROVED`, `IMPLEMENTED`, or `VERIFIED` status recorded; no disposition is finally approved.
- No source code, `patterns.json`, `cases.json`, or shared contract modified; no merge; the only shared publication is this documentation review copy in PR #110.

## 4. Unresolved URL privacy boundaries

### Percent-encoded URLs

Privacy coverage for percent-encoded sensitive values
and encoded invisible characters remains open.

An approved decoding, validation and privacy policy
is required before production acceptance.

### Redirect privacy

Privacy coverage for redirect destinations remains open.

Redirect handling must be reviewed jointly with the
H-05 safe-fetch policy and H-01 privacy requirements.

Existing SSRF and redirect validation tests do not
establish complete redirect PII protection.

## 5. BD-95 extracted-link correction

All 22 shared blocked Unicode marks are removed only
from the trailing boundary of locally extracted links.

Internal blocked marks remain rejected.

Direct URL inputs containing blocked marks remain
rejected.

The shared Unicode mark set is verified against DE.

This correction does not establish complete PII
detection or authorize changes to the shared patterns.

## 6. Acceptance dependencies

- Merge PR #163 after required approvals and CI.
- Record the approved X-13 decision.
- Review the documented known gaps and dispositions.
- Resolve or explicitly disposition percent-encoded
  URL and redirect privacy.
- Verify production privacy integration.
- Obtain formal H-01 acceptance.

X-13 approval does not constitute H-01, X-12,
or production readiness approval.

## 7. Source documents

- data-engineering/contracts/pii/HANDOFF.md
- data-engineering/contracts/pii/cases.json
- docs/data-science/security/PRIVACY_DISPOSITION_REGISTER.md
- docs/data-science/security/BD-95_DS_INTEGRATION_REPORT.md
- docs/data-science/security/OCR_PII_FINDINGS.md


## 2026-12-27 — Approved BD-95 finding reconciliation

This section supersedes the historical finding status
for DS-21 and the specific DS-T-014 LRM/RLM finding only.

Backend (Mohamed) and DE (Ali) confirmed the following
finding-level resolutions for Shared PII v1.2.0:

| Finding | Current status |
|---|---|
| DS-21 (U+200B) | Resolved by approved BD-95 |
| DS-T-014 LRM/RLM finding | Resolved by approved BD-95 |

Historical reproductions and proposed dispositions
above remain preserved for traceability. Earlier
status entries for these two findings are historical.

The remaining twelve findings stay open. No remaining
PII risk or proposed disposition is accepted.

Formal H-01 acceptance remains pending.
The entire DS-T-014 task is not declared complete.
External Provider activation remains unauthorized.
Production readiness is not established.

Reference: PR #163, X-13 and DS-T-004 closure PR #166.
