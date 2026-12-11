using Rasid.Api.IntegrationTests.Fixtures;
using Rasid.Api.IntegrationTests.TestSupport;
using Rasid.Domain.Enums;
using static Rasid.Api.IntegrationTests.TestSupport.ClaimerHarness;

namespace Rasid.Api.IntegrationTests;

public sealed class ScanClaimConcurrencyTests : IClassFixture<SqlServerFixture>
{
    private readonly SqlServerFixture _fixture;

    public ScanClaimConcurrencyTests(SqlServerFixture fixture)
    {
        _fixture = fixture;
    }

    [Fact]
    public async Task Parallel_workers_claim_a_single_job_only_once()
    {
        var cs = await _fixture.CreateMigratedDatabaseAsync();
        var userId = await SeedUserAsync(cs);
        await SeedScanAsync(cs, userId, Start);
        var clock = new ClaimerClock(Start);

        var results = await Task.WhenAll(Enumerable.Range(0, 8).Select(async i =>
        {
            await using var context = SqlServerFixture.CreateContext(cs);
            return await Create(context, clock).ClaimNextAsync($"worker-{i}");
        }));

        results.Count(r => r is not null).Should().Be(1);
    }

    [Fact]
    public async Task Parallel_workers_drain_many_jobs_with_no_double_claims()
    {
        var cs = await _fixture.CreateMigratedDatabaseAsync();
        var userId = await SeedUserAsync(cs);
        var clock = new ClaimerClock(Start);

        var scanIds = new List<Guid>();

        for (var i = 0; i < 12; i++)
        {
            scanIds.Add((await SeedScanAsync(cs, userId, Start)).ScanId);
        }

        var perWorker = await Task.WhenAll(Enumerable.Range(0, 4).Select(async w =>
        {
            await using var context = SqlServerFixture.CreateContext(cs);
            var claimer = Create(context, clock);
            var claimed = new List<Guid>();

            while (await claimer.ClaimNextAsync($"worker-{w}") is { } job)
            {
                claimed.Add(job.ScanId);
            }

            return claimed;
        }));

        var all = perWorker.SelectMany(ids => ids).ToList();

        all.Should().HaveCount(12);
        all.Distinct().Should().HaveCount(12);
        all.Should().BeEquivalentTo(scanIds);
    }

    [Fact]
    public async Task Claim_marks_job_running_and_scan_processing_and_returns_the_input()
    {
        var cs = await _fixture.CreateMigratedDatabaseAsync();
        var userId = await SeedUserAsync(cs);
        var (scanId, jobId) = await SeedScanAsync(cs, userId, Start, content: "win a prize");
        var clock = new ClaimerClock(Start);

        await using var context = SqlServerFixture.CreateContext(cs);
        var claimed = await Create(context, clock).ClaimNextAsync("worker-1");

        claimed.Should().NotBeNull();
        claimed!.JobId.Should().Be(jobId);
        claimed.ScanId.Should().Be(scanId);
        claimed.InputType.Should().Be(InputType.Text);
        claimed.Content.Should().Be("win a prize");
        claimed.AttemptCount.Should().Be(1);
        claimed.DeadlineAt.Should().BeCloseTo(Start.AddSeconds(28), TimeSpan.FromMilliseconds(1));

        var scan = await LoadScanAsync(cs, scanId);
        scan.Status.Should().Be(ScanStatus.Processing);
        scan.Job!.State.Should().Be(JobState.Running);
        scan.Job.WorkerId.Should().Be("worker-1");
        scan.Job.AttemptCount.Should().Be(1);
        scan.Job.LeaseUntil.Should().BeCloseTo(Start.AddSeconds(30), TimeSpan.FromMilliseconds(1));
    }

    [Fact]
    public async Task Job_scheduled_in_the_future_is_not_claimable_yet()
    {
        var cs = await _fixture.CreateMigratedDatabaseAsync();
        var userId = await SeedUserAsync(cs);
        await SeedScanAsync(cs, userId, Start.AddSeconds(10));
        var clock = new ClaimerClock(Start);

        await using var context = SqlServerFixture.CreateContext(cs);

        (await Create(context, clock).ClaimNextAsync("worker-1")).Should().BeNull();
    }

    [Fact]
    public async Task Oldest_job_is_claimed_first()
    {
        var cs = await _fixture.CreateMigratedDatabaseAsync();
        var userId = await SeedUserAsync(cs);
        var older = await SeedScanAsync(cs, userId, Start);
        await SeedScanAsync(cs, userId, Start.AddSeconds(1));
        var clock = new ClaimerClock(Start.AddSeconds(5));

        await using var context = SqlServerFixture.CreateContext(cs);
        var claimed = await Create(context, clock).ClaimNextAsync("worker-1");

        claimed!.ScanId.Should().Be(older.ScanId);
    }

    [Fact]
    public async Task Running_job_with_a_valid_lease_is_not_claimed_again()
    {
        var cs = await _fixture.CreateMigratedDatabaseAsync();
        var userId = await SeedUserAsync(cs);
        await SeedScanAsync(cs, userId, Start, deadlineSeconds: 85);
        var clock = new ClaimerClock(Start);

        await using var first = SqlServerFixture.CreateContext(cs);
        await using var second = SqlServerFixture.CreateContext(cs);

        (await Create(first, clock).ClaimNextAsync("worker-1")).Should().NotBeNull();

        clock.UtcNow = Start.AddSeconds(10);

        (await Create(second, clock).ClaimNextAsync("worker-2")).Should().BeNull();
    }
}