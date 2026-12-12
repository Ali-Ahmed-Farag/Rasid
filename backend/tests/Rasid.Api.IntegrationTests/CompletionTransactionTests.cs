using Microsoft.EntityFrameworkCore;
using Rasid.Api.IntegrationTests.Fixtures;
using Rasid.Api.IntegrationTests.TestSupport;
using Rasid.Application.Common;
using Rasid.Domain.Enums;
using static Rasid.Api.IntegrationTests.TestSupport.ClaimerHarness;
using static Rasid.Api.IntegrationTests.TestSupport.CompletionHarness;

namespace Rasid.Api.IntegrationTests;

public sealed class CompletionTransactionTests : IClassFixture<SqlServerFixture>
{
    private readonly SqlServerFixture _fixture;

    public CompletionTransactionTests(SqlServerFixture fixture)
    {
        _fixture = fixture;
    }

    private async Task<(string Cs, Guid ScanId, Guid JobId, ClaimerClock Clock)> ClaimedScanAsync(string worker = "worker-1")
    {
        var cs = await _fixture.CreateMigratedDatabaseAsync();
        var userId = await SeedUserAsync(cs);
        var (scanId, jobId) = await SeedScanAsync(cs, userId, Start);
        var clock = new ClaimerClock(Start);

        await using var context = SqlServerFixture.CreateContext(cs);
        (await Create(context, clock).ClaimNextAsync(worker)).Should().NotBeNull();

        clock.UtcNow = Start.AddSeconds(5);

        return (cs, scanId, jobId, clock);
    }

    [Fact]
    public async Task Complete_writes_result_evidence_and_closes_scan_and_job()
    {
        var (cs, scanId, _, clock) = await ClaimedScanAsync();

        await using var context = SqlServerFixture.CreateContext(cs);
        var done = await CompletionHarness.CreateCompletion(context, clock).CompleteAsync(scanId, "worker-1", SampleResult());

        done.Should().BeTrue();

        await using var verify = SqlServerFixture.CreateContext(cs);
        var scan = await verify.Scans.AsNoTracking().Include(x => x.Result).Include(x => x.Evidence).Include(x => x.Job)
            .SingleAsync(x => x.Id == scanId);

        scan.Status.Should().Be(ScanStatus.Completed);
        scan.CompletedAt.Should().BeCloseTo(Start.AddSeconds(5), TimeSpan.FromMilliseconds(1));
        scan.Result.Should().NotBeNull();
        scan.Result!.Verdict.Should().Be(Verdict.Dangerous);
        scan.Evidence.OrderBy(e => e.Ordinal).Select(e => e.Type).Should().Equal(SourceType.ThreatFeed, SourceType.ModelAnalysis);
        scan.Job!.State.Should().Be(JobState.Completed);
        scan.Job.WorkerId.Should().BeNull();
        scan.Job.LeaseUntil.Should().BeNull();
    }

    [Fact]
    public async Task Second_completion_of_the_same_scan_writes_nothing()
    {
        var (cs, scanId, _, clock) = await ClaimedScanAsync();

        await using var context = SqlServerFixture.CreateContext(cs);
        var service = CompletionHarness.CreateCompletion(context, clock);

        (await service.CompleteAsync(scanId, "worker-1", SampleResult())).Should().BeTrue();
        (await service.CompleteAsync(scanId, "worker-1", SampleResult())).Should().BeFalse();

        await using var verify = SqlServerFixture.CreateContext(cs);
        (await verify.ScanResults.CountAsync()).Should().Be(1);
        (await verify.Evidence.CountAsync()).Should().Be(2);
    }

    [Fact]
    public async Task Completion_by_a_worker_that_lost_the_lease_writes_nothing()
    {
        var (cs, scanId, _, clock) = await ClaimedScanAsync("worker-1");

        await using var context = SqlServerFixture.CreateContext(cs);

        (await CompletionHarness.CreateCompletion(context, clock).CompleteAsync(scanId, "intruder", SampleResult())).Should().BeFalse();

        await using var verify = SqlServerFixture.CreateContext(cs);
        (await verify.ScanResults.CountAsync()).Should().Be(0);

        var scan = await LoadScanAsync(cs, scanId);
        scan.Status.Should().Be(ScanStatus.Processing);
        scan.Job!.State.Should().Be(JobState.Running);
    }

    [Fact]
    public async Task Failure_in_the_middle_of_the_transaction_rolls_everything_back()
    {
        var (cs, scanId, _, clock) = await ClaimedScanAsync();

        await using var context = SqlServerFixture.CreateContext(cs);

        // 9 مصادر: الـ Ordinal الأخير = 8، وEvidence.Create بيرفضه بعد ما الـ UPDATE الأول اتنفذ.
        var act = () => CompletionHarness.CreateCompletion(context, clock).CompleteAsync(scanId, "worker-1", SampleResult(sourcesCount: 9));

        await act.Should().ThrowAsync<ArgumentOutOfRangeException>();

        await using var verify = SqlServerFixture.CreateContext(cs);
        (await verify.ScanResults.CountAsync()).Should().Be(0);
        (await verify.Evidence.CountAsync()).Should().Be(0);

        var scan = await LoadScanAsync(cs, scanId);
        scan.Status.Should().Be(ScanStatus.Processing);
        scan.CompletedAt.Should().BeNull();
        scan.Job!.State.Should().Be(JobState.Running);
    }

    [Fact]
    public async Task Fail_marks_scan_and_job_failed_and_clears_the_content()
    {
        var (cs, scanId, _, clock) = await ClaimedScanAsync();

        await using var context = SqlServerFixture.CreateContext(cs);

        (await CompletionHarness.CreateCompletion(context, clock).FailAsync(scanId, "worker-1", ErrorCodes.AiTimeout)).Should().BeTrue();

        var scan = await LoadScanAsync(cs, scanId);
        scan.Status.Should().Be(ScanStatus.Failed);
        scan.ErrorCode.Should().Be(ErrorCodes.AiTimeout);
        scan.Content.Should().BeNull();
        scan.Job!.State.Should().Be(JobState.Failed);
        scan.Job.LastErrorCode.Should().Be(ErrorCodes.AiTimeout);
        scan.Job.WorkerId.Should().BeNull();
    }

    [Fact]
    public async Task Fail_by_a_non_owner_writes_nothing()
    {
        var (cs, scanId, _, clock) = await ClaimedScanAsync("worker-1");

        await using var context = SqlServerFixture.CreateContext(cs);

        (await CompletionHarness.CreateCompletion(context, clock).FailAsync(scanId, "intruder", ErrorCodes.InternalError)).Should().BeFalse();

        var scan = await LoadScanAsync(cs, scanId);
        scan.Status.Should().Be(ScanStatus.Processing);
        scan.Content.Should().Be("hello");
    }
}