using Microsoft.EntityFrameworkCore;
using Rasid.Api.IntegrationTests.Fixtures;
using Rasid.Api.IntegrationTests.TestSupport;
using Rasid.Application.Common;
using Rasid.Domain.Enums;
using static Rasid.Api.IntegrationTests.TestSupport.ClaimerHarness;

namespace Rasid.Api.IntegrationTests;

public sealed class ScanRecoveryTests : IClassFixture<SqlServerFixture>
{
    private readonly SqlServerFixture _fixture;

    public ScanRecoveryTests(SqlServerFixture fixture)
    {
        _fixture = fixture;
    }

    [Fact]
    public async Task Expired_lease_is_reclaimed_by_another_worker_and_the_old_worker_loses_ownership()
    {
        var cs = await _fixture.CreateMigratedDatabaseAsync();
        var userId = await SeedUserAsync(cs);
        var (scanId, _) = await SeedScanAsync(cs, userId, Start, deadlineSeconds: 85);
        var clock = new ClaimerClock(Start);

        await using var ctx1 = SqlServerFixture.CreateContext(cs);
        await using var ctx2 = SqlServerFixture.CreateContext(cs);
        var worker1 = Create(ctx1, clock);
        var worker2 = Create(ctx2, clock);

        var first = await worker1.ClaimNextAsync("worker-1");

        clock.UtcNow = Start.AddSeconds(31);

        var second = await worker2.ClaimNextAsync("worker-2");

        second.Should().NotBeNull();
        second!.ScanId.Should().Be(scanId);
        second.AttemptCount.Should().Be(2);

        (await worker1.HeartbeatAsync(first!.JobId, "worker-1")).Should().BeFalse();

        var scan = await LoadScanAsync(cs, scanId);
        scan.Status.Should().Be(ScanStatus.Processing);
        scan.Job!.WorkerId.Should().Be("worker-2");
    }

    [Fact]
    public async Task Expired_lease_after_the_deadline_fails_the_scan_instead_of_running_it()
    {
        var cs = await _fixture.CreateMigratedDatabaseAsync();
        var userId = await SeedUserAsync(cs);
        var (scanId, _) = await SeedScanAsync(cs, userId, Start);
        var clock = new ClaimerClock(Start);

        await using var context = SqlServerFixture.CreateContext(cs);
        var claimer = Create(context, clock);

        (await claimer.ClaimNextAsync("worker-1")).Should().NotBeNull();

        clock.UtcNow = Start.AddSeconds(31);

        (await claimer.ClaimNextAsync("worker-2")).Should().BeNull();

        var scan = await LoadScanAsync(cs, scanId);
        scan.Status.Should().Be(ScanStatus.Failed);
        scan.ErrorCode.Should().Be(ErrorCodes.AiTimeout);
        scan.Content.Should().BeNull();
        scan.Job!.State.Should().Be(JobState.Failed);
    }

    [Fact]
    public async Task Job_whose_deadline_passed_before_any_claim_fails_instead_of_running()
    {
        var cs = await _fixture.CreateMigratedDatabaseAsync();
        var userId = await SeedUserAsync(cs);
        var (scanId, _) = await SeedScanAsync(cs, userId, Start);
        var clock = new ClaimerClock(Start.AddSeconds(29));

        await using var context = SqlServerFixture.CreateContext(cs);

        (await Create(context, clock).ClaimNextAsync("worker-1")).Should().BeNull();

        var scan = await LoadScanAsync(cs, scanId);
        scan.Status.Should().Be(ScanStatus.Failed);
        scan.ErrorCode.Should().Be(ErrorCodes.AiTimeout);
        scan.Job!.State.Should().Be(JobState.Failed);
    }

    [Fact]
    public async Task Exhausted_attempts_fail_the_scan()
    {
        var cs = await _fixture.CreateMigratedDatabaseAsync();
        var userId = await SeedUserAsync(cs);
        var (scanId, _) = await SeedScanAsync(cs, userId, Start, deadlineSeconds: 85);
        var clock = new ClaimerClock(Start);

        await using var context = SqlServerFixture.CreateContext(cs);
        var claimer = Create(context, clock);

        (await claimer.ClaimNextAsync("w1"))!.AttemptCount.Should().Be(1);

        clock.UtcNow = Start.AddSeconds(31);
        (await claimer.ClaimNextAsync("w2"))!.AttemptCount.Should().Be(2);

        clock.UtcNow = Start.AddSeconds(62);
        (await claimer.ClaimNextAsync("w3")).Should().BeNull();

        var scan = await LoadScanAsync(cs, scanId);
        scan.Status.Should().Be(ScanStatus.Failed);
        scan.ErrorCode.Should().Be(ErrorCodes.InternalError);
        scan.Content.Should().BeNull();
        scan.Job!.State.Should().Be(JobState.Failed);
    }

    [Fact]
    public async Task Job_of_a_cancelled_scan_is_discarded_not_executed()
    {
        var cs = await _fixture.CreateMigratedDatabaseAsync();
        var userId = await SeedUserAsync(cs);
        var (scanId, _) = await SeedScanAsync(cs, userId, Start);
        var clock = new ClaimerClock(Start);

        await using var context = SqlServerFixture.CreateContext(cs);
        await context.Database.ExecuteSqlInterpolatedAsync($"UPDATE dbo.Scans SET Status = N'Cancelled' WHERE Id = {scanId}");

        (await Create(context, clock).ClaimNextAsync("worker-1")).Should().BeNull();

        var scan = await LoadScanAsync(cs, scanId);
        scan.Status.Should().Be(ScanStatus.Cancelled);
        scan.Job!.State.Should().Be(JobState.Cancelled);
    }

    [Fact]
    public async Task Heartbeat_extends_the_lease_only_for_the_owner()
    {
        var cs = await _fixture.CreateMigratedDatabaseAsync();
        var userId = await SeedUserAsync(cs);
        var (scanId, _) = await SeedScanAsync(cs, userId, Start);
        var clock = new ClaimerClock(Start);

        await using var context = SqlServerFixture.CreateContext(cs);
        var claimer = Create(context, clock);
        var claimed = await claimer.ClaimNextAsync("worker-1");

        clock.UtcNow = Start.AddSeconds(10);

        (await claimer.HeartbeatAsync(claimed!.JobId, "intruder")).Should().BeFalse();
        (await claimer.HeartbeatAsync(claimed.JobId, "worker-1")).Should().BeTrue();

        var scan = await LoadScanAsync(cs, scanId);
        scan.Job!.LeaseUntil.Should().BeCloseTo(Start.AddSeconds(40), TimeSpan.FromMilliseconds(1));
    }

    [Fact]
    public async Task Schedule_retry_requeues_with_backoff_and_the_next_claim_is_attempt_two()
    {
        var cs = await _fixture.CreateMigratedDatabaseAsync();
        var userId = await SeedUserAsync(cs);
        var (scanId, _) = await SeedScanAsync(cs, userId, Start);
        var clock = new ClaimerClock(Start);

        await using var context = SqlServerFixture.CreateContext(cs);
        var claimer = Create(context, clock);
        var claimed = await claimer.ClaimNextAsync("worker-1");

        (await claimer.ScheduleRetryAsync(claimed!.JobId, "intruder", TimeSpan.FromSeconds(2), ErrorCodes.AiUnavailable)).Should().BeFalse();
        (await claimer.ScheduleRetryAsync(claimed.JobId, "worker-1", TimeSpan.FromSeconds(2), ErrorCodes.AiUnavailable)).Should().BeTrue();

        var queued = await LoadScanAsync(cs, scanId);
        queued.Status.Should().Be(ScanStatus.Processing);
        queued.Job!.State.Should().Be(JobState.Queued);
        queued.Job.WorkerId.Should().BeNull();
        queued.Job.LastErrorCode.Should().Be(ErrorCodes.AiUnavailable);

        clock.UtcNow = Start.AddSeconds(1);
        (await claimer.ClaimNextAsync("worker-1")).Should().BeNull();

        clock.UtcNow = Start.AddSeconds(2);
        var retry = await claimer.ClaimNextAsync("worker-1");

        retry.Should().NotBeNull();
        retry!.AttemptCount.Should().Be(2);
    }

    [Fact]
    public async Task FailExpired_fails_only_overdue_pending_and_processing_scans()
    {
        var cs = await _fixture.CreateMigratedDatabaseAsync();
        var userId = await SeedUserAsync(cs);
        var clock = new ClaimerClock(Start);

        var processing = await SeedScanAsync(cs, userId, Start);

        await using var context = SqlServerFixture.CreateContext(cs);
        var claimer = Create(context, clock);
        await claimer.ClaimNextAsync("worker-1");

        var pending = await SeedScanAsync(cs, userId, Start);
        var fresh = await SeedScanAsync(cs, userId, Start, deadlineSeconds: 85);

        clock.UtcNow = Start.AddSeconds(30);

        (await claimer.FailExpiredAsync()).Should().Be(2);

        foreach (var id in new[] { processing, pending })
        {
            var scan = await LoadScanAsync(cs, id.ScanId);
            scan.Status.Should().Be(ScanStatus.Failed);
            scan.ErrorCode.Should().Be(ErrorCodes.AiTimeout);
            scan.Content.Should().BeNull();
            scan.Job!.State.Should().Be(JobState.Failed);
        }

        var untouched = await LoadScanAsync(cs, fresh.ScanId);
        untouched.Status.Should().Be(ScanStatus.Pending);
        untouched.Content.Should().Be("hello");
        untouched.Job!.State.Should().Be(JobState.Queued);

        (await claimer.FailExpiredAsync()).Should().Be(0);
    }
}