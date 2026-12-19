# Link Checker

Task: DS-T-010. Status: In progress.

## Implemented scope

- Select at most three normalized unique links: input URL first, then
  extracted links in appearance order.
- Reject credentials on the original input URL.
- Route every selected fetch through the H-05 fetcher.
- Revalidate redirect destinations through the existing fetcher.
- Expose internal structural metadata only: original selected URL scheme/host,
  final HTTP status and redirect count.
- Do not pass page bodies to an LLM or include them in agent results.
- Send only minimized URL indicators to the injected feed client:
  remove userinfo, query and fragment; preserve path.
- Validate retrieved ThreatFeed source descriptors using the response contract.
- Reject evidence URLs that echo the checked target.
- Deduplicate and bound source lists.
- Preserve partial evidence when a later operation fails.
- Skip when no links exist.
- Continue remaining selected links after local fetch or optional-feed
  failure while the agent deadline permits.
- Retain valid sources and structural metadata from successful operations.
- Record internal failure position, stage, code and policy-rejection flag
  without copying URLs, bodies or exception messages.
- Propagate throttling with safe Retry-After and preserve cancellation.
- Distinguish transport failures/timeouts from fetch policy rejection.
- Classify destination, URL, response and other policy rejection separately.
- Set unsafe_blocked only for destination blocks.
- Require an explicit unsafe-link status; no production default is chosen.
- Provide a scripted offline feed stub without storing request indicators.
- Produce no safety verdict and emit no content logs.

## Historical initial-implementation evidence

Windows/Python 3.11.8: 24 link tests and seven feed tests passed.
Fetcher regression groups also passed after typed failure handling changed.
No full Windows-suite count is recorded without its terminal output.

Independent review archive on Linux/Python 3.12.16: all 314 tests passed
without skips using requirements-test.lock.txt. pip check passed.

Tests use offline feed/transport substitutes. H-05 integration tests exercise
the real fetcher orchestration with controlled DNS answers. These results
do not establish deployment network isolation or real feed behavior.

## Remaining work and limitations

- X-02 provider selection, feed ownership/licenses/privacy and real feed
  integration remain pending.
- URL path components may still contain sensitive information. Indicator
  adequacy and privacy must be verified before external activation.
- No registered-domain implementation or Public Suffix policy is selected.
- Feed lookups currently cover selected URLs, not every redirect target.
- Source descriptors need real adapter retrieval and public-page provenance.
- Missing feed results mean no evidence, not Safe.
- Unsafe-link status remains caller-supplied pending the shared label decision.
  Policy rejection is not a maliciousness verdict.
- Real provider retries, deployment network evidence and operational limits
  remain unverified; each feed call currently has one attempt.
- The structural host is the original selected host, not the final redirect host.
- Production orchestrator/routes and actual feed construction are not wired.
- Preserve OQ-14, X-02, TD-SP-02 and other recorded decision statuses.
- B1 decisions remain provisional pending X-12.

## 2026-12-19 shared service-error update

See AGENT_ERROR_HANDLING.md and the dated progress record for the
357-test locked Linux run and current error classification.
This update supersedes earlier isolation of malformed model output.
Ordinary optional failures retain their existing isolation behavior.
The task remains In progress.

## 2026-12-19 per-link failure isolation

### Implemented scope

Local fetch transport failures, typed fetch timeouts and fetch-policy
rejections are handled inside the selected-link loop.
Ordinary optional-feed errors are also isolated per selected link.
The remaining links are processed while the shared agent deadline permits.

A rejected fetch is not retried and does not trigger a feed lookup.
Valid sources from earlier and later links are retained.
At most the existing three selected links are considered.

Internal LinkFailure entries record zero-based selected position, stage,
established error code when applicable and policy_rejected.
They contain no URL, body or exception text and are not public API fields.

For local failures, error_code retains the first non-null diagnostic code.
The failures list preserves all recorded causes in selection order.
This is not a severity rule for concurrent service errors.
An agent-wide fatal timeout overrides the summary with ai_timeout.

Cancellation, rate_limited with safe retry guidance and pii_scrub_failed
stop processing. No extra attempt is added.
The final monotonic check also catches expired synchronous source-assembly
time before returning success. It does not preempt synchronous work.

### Verified evidence

The tested implementation working tree is based on
2787accda854aed26d5a35b65019d724a27804b4.

Command bash ai/scripts/run_ci_tests.sh completed in Codespaces.
The locked Linux suite passed 385 tests in 9.149 seconds.
There were zero failures, errors or skips.
Thirteen new methods cover first/middle/last local failures,
retained evidence, actual fetcher address validation with offline transport
substitutes, service cutoffs, cancellation and deadline behavior.

The private-address test confirms the actual fetcher does not invoke the
connection substitute for the blocked answer and proceeds to the third link.
All network-facing operations in these tests use offline substitutes.

The three existing failure-detection checks passed.
pip check and git diff --check passed.
Test containers used external networking disabled with loopback available.
Documentation was updated after the successful implementation run.
Earlier evidence totals remain historical checkpoints.

### Remaining acceptance and preserved decisions

DS-T-010 remains In progress.

When all recorded failures are fetch-policy rejections, the existing
caller-supplied unsafe_link_status still determines the overall label.
This includes a caller-supplied Skipped label even if other links yielded
sources. The failure metadata and retained evidence remain available.
No production default or final safety verdict is selected.

FetchPolicyError still covers multiple rejection reasons, including
destination and response-policy rejection. The legacy unsafe_blocked flag
does not establish maliciousness. More detailed rejection classification
and the shared unsafe-label decision remain outstanding.

Real feed integration, minimal indicator/privacy policy, genuine source
provenance, deployment egress evidence and operational measurements remain.
Cancellation of a resolver wait does not prove its worker thread stopped.
Production orchestration and concurrent error decisions retain their
existing owning tasks.

The correction commit is recorded under
`fix(ds): isolate optional link failures within agent deadline`.
No OpenAPI change is introduced.
DS-T-011 remains Not started.

## 2026-12-20 fetch rejection classification

The tested implementation working tree is based on
986c96e7142ff05e06c6ffa28a68a40cd25f156d.

Internal FetchPolicyError subclasses now distinguish destination blocks,
unsupported URL forms and response-format/content/limit rejection.
Transport failures and timeouts retain their existing distinct types.

LinkFailure now records rejection_kind as internal metadata.
unsafe_blocked is set only for destination blocks.
The caller-supplied unsafe_link_status applies only when all failures
are destination blocks. Response, URL and generic policy rejection produce
Failed even when that caller label is Skipped.

The existing generic exception messages remain fixed and content-free.
Consumers must use exception types and metadata rather than infer meaning
from the legacy message string.

Fetch limits, address restrictions, peer checks, redirect revalidation,
connection cleanup and per-link failure isolation are preserved.
No new public error code or OpenAPI field is introduced.

Command bash ai/scripts/run_ci_tests.sh passed in Codespaces.
Container Python was 3.11.18.
All 398 tests passed in 9.590 seconds without failures, errors or skips.
Ten new methods cover destination/URL/response distinctions, peer checks,
headers/body/media/encoding rejection, redirect classification, transport
and timeout handling, and propagation through the actual HTTP parser,
fetcher and link agent using offline transports.

The three existing failure-detection checks passed.
pip check and git diff --check passed.
Test containers used external networking disabled with loopback available.
The image identifier printed by the runner was
sha256:d03b6d054df1091c04d08ad5c75adbd7d330b0bb324aafdd46b64a90dbcd9a47.

Documentation was updated after the successful implementation run.
This supersedes earlier pending classification notes and the older
policy-only application of unsafe_link_status.

DS-T-005 and DS-T-010 remain In progress.
Destination blocking is not a maliciousness verdict.
Real provider/source integration, minimal indicator privacy policy,
approved destination labels, deployment egress evidence and operational
measurements remain outstanding.

Implementation is recorded under
`fix(ds): distinguish blocked destinations from rejected responses`.
Resolve its resulting hash from Git history.
DS-T-011 remains Not started.
