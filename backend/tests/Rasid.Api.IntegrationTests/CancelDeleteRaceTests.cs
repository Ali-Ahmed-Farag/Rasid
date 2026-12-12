using Microsoft.EntityFrameworkCore;
using Rasid.Api.IntegrationTests.Fixtures;
using Rasid.Api.IntegrationTests.TestSupport;
using Rasid.Application.Common;
using Rasid.Domain.Enums;
using static Rasid.Api.IntegrationTests.TestSupport.ClaimerHarness;
using static Rasid.Api.IntegrationTests.TestSupport.CompletionHarness;

namespace Rasid.Api.IntegrationTests;

public sealed class CancelDeleteRaceTests : IClassFixture<SqlServerFixture>
{
    private readonly SqlServerFixture _fixture;

    public CancelDeleteRaceTests(SqlServerFixture fixture)
    {
        _fixture = fixture;
    }

    private async Task<(string Cs, Guid ScanId, ClaimerClock Clock)> ClaimedScanAsync()
    {
        var cs = await _fixture.CreateMigratedDatabaseAsync();
        var userId = await SeedUserAsync(cs);
        var (scanId, _) = await SeedScanAsync(cs, userId, Start);
        var clock = new ClaimerClock(Start);

        await using var context = SqlServerFixture.CreateContext(cs);
        await Create(context, clock).ClaimNextAsync("worker-1");

        clock.UtcNow = Start.AddSeconds(5);

        return (cs, scanId, clock);
    }

    [Fact]
    public async Task Late_result_after_cancel_writes_nothing()
    {
        var (cs, scanId, clock) = await ClaimedScanAsync();

        await using var context = SqlServerFixture.CreateContext(cs);
        await context.Database.ExecuteSqlInterpolatedAsync(
            $"UPDATE dbo.Scans SET Status = N'Cancelled', Content = NULL WHERE Id = {scanId}; UPDATE dbo.ScanJobs SET State = N'Cancelled', WorkerId = NULL, LeaseUntil = NULL WHERE ScanId = {scanId}");

        (await CompletionHarness.CreateCompletion(context, clock).CompleteAsync(scanId, "worker-1", SampleResult())).Should().BeFalse();

        await using var verify = SqlServerFixture.CreateContext(cs);
        (await verify.ScanResults.CountAsync()).Should().Be(0);
        (await verify.Evidence.CountAsync()).Should().Be(0);

        (await LoadScanAsync(cs, scanId)).Status.Should().Be(ScanStatus.Cancelled);
    }

    [Fact]
    public async Task Late_result_after_delete_writes_nothing()
    {
        var (cs, scanId, clock) = await ClaimedScanAsync();

        await using var context = SqlServerFixture.CreateContext(cs);
        await context.Database.ExecuteSqlInterpolatedAsync($"DELETE FROM dbo.Scans WHERE Id = {scanId}");

        (await CompletionHarness.CreateCompletion(context, clock).CompleteAsync(scanId, "worker-1", SampleResult())).Should().BeFalse();

        await using var verify = SqlServerFixture.CreateContext(cs);
        (await verify.Scans.CountAsync()).Should().Be(0);
        (await verify.ScanResults.CountAsync()).Should().Be(0);
        (await verify.Evidence.CountAsync()).Should().Be(0);
    }

    [Fact]
    public async Task Late_failure_after_cancel_does_not_overwrite_the_cancelled_state()
    {
        var (cs, scanId, clock) = await ClaimedScanAsync();

        await using var context = SqlServerFixture.CreateContext(cs);
        await context.Database.ExecuteSqlInterpolatedAsync(
            $"UPDATE dbo.Scans SET Status = N'Cancelled', Content = NULL WHERE Id = {scanId}; UPDATE dbo.ScanJobs SET State = N'Cancelled', WorkerId = NULL, LeaseUntil = NULL WHERE ScanId = {scanId}");

        (await CompletionHarness.CreateCompletion(context, clock).FailAsync(scanId, "worker-1", ErrorCodes.AiTimeout)).Should().BeFalse();

        var scan = await LoadScanAsync(cs, scanId);
        scan.Status.Should().Be(ScanStatus.Cancelled);
        scan.ErrorCode.Should().BeNull();
    }
}