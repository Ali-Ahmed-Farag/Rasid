using Microsoft.EntityFrameworkCore;
using Rasid.Api.IntegrationTests.Fixtures;
using Rasid.Api.IntegrationTests.TestSupport;
using Rasid.Application.Interfaces;
using Rasid.Domain.Enums;
using Rasid.Infrastructure.Persistence;
using static Rasid.Api.IntegrationTests.TestSupport.ClaimerHarness;
using static Rasid.Api.IntegrationTests.TestSupport.CompletionHarness;

namespace Rasid.Api.IntegrationTests;

public sealed class ScanCancelRaceTests : IClassFixture<SqlServerFixture>
{
    private readonly SqlServerFixture _fixture;

    public ScanCancelRaceTests(SqlServerFixture fixture)
    {
        _fixture = fixture;
    }

    private static ScanCanceller Canceller(AppDbContext db, ClaimerClock clock) => new(db, clock, TestFiles.Store);

    [Fact]
    public async Task Cancel_after_completion_never_overwrites_the_completed_scan()
    {
        var cs = await _fixture.CreateMigratedDatabaseAsync();
        var userId = await SeedUserAsync(cs);
        var (scanId, _) = await SeedScanAsync(cs, userId, Start);
        var clock = new ClaimerClock(Start);

        await using var ctx = SqlServerFixture.CreateContext(cs);
        await Create(ctx, clock).ClaimNextAsync("worker-1");
        clock.UtcNow = Start.AddSeconds(5);
        (await CreateCompletion(ctx, clock).CompleteAsync(scanId, "worker-1", SampleResult())).Should().BeTrue();

        var outcome = await Canceller(ctx, clock).TryCancelAsync(scanId, userId);

        outcome.Should().Be(CancelOutcome.AlreadyFinished);

        var scan = await LoadScanAsync(cs, scanId);
        scan.Status.Should().Be(ScanStatus.Completed);

        await using var verify = SqlServerFixture.CreateContext(cs);
        (await verify.ScanResults.CountAsync()).Should().Be(1);
    }

    [Fact]
    public async Task Cancel_on_a_processing_scan_clears_the_content_and_closes_the_job()
    {
        var cs = await _fixture.CreateMigratedDatabaseAsync();
        var userId = await SeedUserAsync(cs);
        var (scanId, _) = await SeedScanAsync(cs, userId, Start);
        var clock = new ClaimerClock(Start);

        await using var ctx = SqlServerFixture.CreateContext(cs);
        await Create(ctx, clock).ClaimNextAsync("worker-1");

        (await Canceller(ctx, clock).TryCancelAsync(scanId, userId)).Should().Be(CancelOutcome.Cancelled);

        var scan = await LoadScanAsync(cs, scanId);
        scan.Status.Should().Be(ScanStatus.Cancelled);
        scan.Content.Should().BeNull();
        scan.Job!.State.Should().Be(JobState.Cancelled);
        scan.Job.WorkerId.Should().BeNull();

        // الإكمال المتأخر بعد الإلغاء ما يكتبش.
        (await CreateCompletion(ctx, clock).CompleteAsync(scanId, "worker-1", SampleResult())).Should().BeFalse();
    }

    [Fact]
    public async Task Cancel_is_idempotent_and_conflicts_on_failed_and_hides_other_users_scans()
    {
        var cs = await _fixture.CreateMigratedDatabaseAsync();
        var userId = await SeedUserAsync(cs);
        var otherId = await SeedUserAsync(cs);
        var (scanId, _) = await SeedScanAsync(cs, userId, Start);
        var (failedId, _) = await SeedScanAsync(cs, userId, Start);
        var clock = new ClaimerClock(Start);

        await using var ctx = SqlServerFixture.CreateContext(cs);
        await ctx.Database.ExecuteSqlInterpolatedAsync($"UPDATE dbo.Scans SET Status = N'Failed' WHERE Id = {failedId}");
        var canceller = Canceller(ctx, clock);

        (await canceller.TryCancelAsync(scanId, userId)).Should().Be(CancelOutcome.Cancelled);
        (await canceller.TryCancelAsync(scanId, userId)).Should().Be(CancelOutcome.AlreadyCancelled);
        (await canceller.TryCancelAsync(failedId, userId)).Should().Be(CancelOutcome.AlreadyFinished);
        (await canceller.TryCancelAsync(scanId, otherId)).Should().Be(CancelOutcome.NotFound);
        (await canceller.TryCancelAsync(Guid.NewGuid(), userId)).Should().Be(CancelOutcome.NotFound);
    }
}
