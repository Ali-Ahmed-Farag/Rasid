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
