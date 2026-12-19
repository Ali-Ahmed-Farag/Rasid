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
- Skip when no links exist; isolate ordinary failures.
- Propagate throttling with safe Retry-After and preserve cancellation.
- Distinguish transport failures/timeouts from fetch policy rejection.
- Require an explicit unsafe-link status; no production default is chosen.
- Provide a scripted offline feed stub without storing request indicators.
- Produce no safety verdict and emit no content logs.

## Evidence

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
