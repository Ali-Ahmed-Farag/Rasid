using System.Globalization;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Options;
using Rasid.Api.IntegrationTests.Fixtures;
using Rasid.Api.IntegrationTests.TestSupport;
using Rasid.Application.Common;
using Rasid.Application.Common.Exceptions;
using Rasid.Application.DTOs.Scans;
using Rasid.Application.Interfaces;
using Rasid.Application.Options;
using Rasid.Application.Services;
using Rasid.Application.Validators;
using Rasid.Domain.Entities;
using Rasid.Domain.Enums;
using Rasid.Domain.ValueObjects;
using Rasid.Infrastructure.Images;
using Rasid.Infrastructure.Persistence;

namespace Rasid.Api.IntegrationTests;

public sealed class ScanServiceTests : IClassFixture<SqlServerFixture>
{
    private static readonly DateTime Now = new(2026, 12, 11, 10, 0, 0, DateTimeKind.Utc);

    private readonly SqlServerFixture _fixture;

    public ScanServiceTests(SqlServerFixture fixture)
    {
        _fixture = fixture;
    }

    private static ScanService CreateService(AppDbContext db, Guid userId, DateTime? now = null) =>
        new(
            db,
            new StubCurrentUser(userId),
            new StubClock(now ?? Now),
            new ScanCanceller(db, new StubClock(now ?? Now), TestFiles.Store),
            Microsoft.Extensions.Options.Options.Create(new ScanOptions()),
            new CreateScanRequestValidator(),
            new PageQueryValidator(),
            new ImageInspector(Microsoft.Extensions.Options.Options.Create(new ImageOptions())),
            TestFiles.Store);

    private static async Task<User> SeedUserAsync(string connectionString, string email)
    {
        var user = User.Create(email, "Ali", "hash", Now);

        await using var ctx = SqlServerFixture.CreateContext(connectionString);
        ctx.Users.Add(user);
        await ctx.SaveChangesAsync();

        return user;
    }

    private static async Task<T> InCultureAsync<T>(string culture, Func<Task<T>> action)
    {
        var original = CultureInfo.CurrentUICulture;

        try
        {
            CultureInfo.CurrentUICulture = new CultureInfo(culture);
            return await action();
        }
        finally
        {
            CultureInfo.CurrentUICulture = original;
        }
    }

    [Fact]
    public async Task CreateAsync_writes_scan_and_job_atomically_with_28s_deadline()
    {
        var connectionString = await _fixture.CreateMigratedDatabaseAsync();
        var user = await SeedUserAsync(connectionString, "create@example.com");

        await using var ctx = SqlServerFixture.CreateContext(connectionString);
        var service = CreateService(ctx, user.Id);

        var accepted = await service.CreateAsync(new CreateScanRequest(InputType.Text, "check this message"));

        accepted.Status.Should().Be(ScanStatus.Pending);
        accepted.InputType.Should().Be(InputType.Text);
        accepted.CreatedAt.Should().Be(Now);

        await using var verify = SqlServerFixture.CreateContext(connectionString);
        var scan = await verify.Scans.Include(x => x.Job).SingleAsync(x => x.Id == accepted.Id);

        scan.DeadlineAt.Should().Be(Now.AddSeconds(28));
        scan.Content.Should().Be("check this message");
        scan.Job.Should().NotBeNull();
        scan.Job!.State.Should().Be(JobState.Queued);
    }

    [Fact]
    public async Task GetAsync_returns_not_found_for_other_user()
    {
        var connectionString = await _fixture.CreateMigratedDatabaseAsync();
        var owner = await SeedUserAsync(connectionString, "owner@example.com");
        var other = await SeedUserAsync(connectionString, "other@example.com");

        Guid scanId;
        await using (var ctx = SqlServerFixture.CreateContext(connectionString))
        {
            scanId = (await CreateService(ctx, owner.Id).CreateAsync(new CreateScanRequest(InputType.Text, "secret"))).Id;
        }

        await using (var ctx = SqlServerFixture.CreateContext(connectionString))
        {
            Func<Task> act = () => CreateService(ctx, other.Id).GetAsync(scanId);

            await act.Should().ThrowAsync<NotFoundException>();
        }
    }

    [Fact]
    public async Task GetAsync_shapes_pending_processing_completed_and_failed_with_localization()
    {
        var connectionString = await _fixture.CreateMigratedDatabaseAsync();
        var user = await SeedUserAsync(connectionString, "shapes@example.com");

        var pending = Scan.Create(user.Id, InputType.Text, "p", null, Now, Now.AddSeconds(28));
        var processing = Scan.Create(user.Id, InputType.Text, "pr", null, Now, Now.AddSeconds(28));
        processing.StartProcessing();

        var completed = Scan.Create(user.Id, InputType.Text, "c", null, Now, Now.AddSeconds(28));
        completed.StartProcessing();
        completed.Complete(Now.AddSeconds(5));

        var failed = Scan.Create(user.Id, InputType.Link, "https://example.org", null, Now, Now.AddSeconds(28));
        failed.Fail(ErrorCodes.AiTimeout);

        var result = ScanResult.Create(
            completed.Id,
            Verdict.Dangerous,
            Category.Scam,
            0.91m,
            LocalizedText.Bilingual("ملخص عربي", "English summary"),
            new[] { LocalizedText.Bilingual("سبب 1", "Reason 1") },
            ExtractedData.Create(new[] { "claim" }, null, null, null),
            AgentStatuses.All(AgentStatus.Succeeded),
            null);

        var ev1 = Evidence.Create(completed.Id, SourceType.ThreatFeed, "PhishTank", "https://example.org/p", 0);
        var ev2 = Evidence.Create(completed.Id, SourceType.ModelAnalysis, "ignored", null, 1);
        var ev3 = Evidence.Create(completed.Id, SourceType.UserReports, "ignored", null, 2);

        await using (var write = SqlServerFixture.CreateContext(connectionString))
        {
            write.Scans.AddRange(pending, processing, completed, failed);
            write.ScanResults.Add(result);
            write.Evidence.AddRange(ev1, ev2, ev3);
            await write.SaveChangesAsync();
        }

        await using var read = SqlServerFixture.CreateContext(connectionString);
        var service = CreateService(read, user.Id);

        var pendingDto = await service.GetAsync(pending.Id);
        pendingDto.Verdict.Should().BeNull();
        pendingDto.Agents.Should().Be(AgentsDto.From(AgentStatuses.AllPending));

        var processingDto = await service.GetAsync(processing.Id);
        processingDto.Agents.Should().Be(AgentsDto.From(AgentStatuses.AllRunning));

        var completedEn = await InCultureAsync("en", () => service.GetAsync(completed.Id));
        completedEn.Summary.Should().Be("English summary");
        completedEn.Reasons.Should().Equal("Reason 1");
        completedEn.Sources.Select(s => s.Title).Should().Equal("PhishTank", "System analysis", "Reviewed anonymized user reports");

        var completedAr = await InCultureAsync("ar", () => service.GetAsync(completed.Id));
        completedAr.Summary.Should().Be("ملخص عربي");
        completedAr.Sources.Select(s => s.Title).Should().Equal("PhishTank", "تحليل النظام", "بلاغات مستخدمين مجهولي الهوية تمت مراجعتها");

        var failedEn = await InCultureAsync("en", () => service.GetAsync(failed.Id));
        var failedAr = await InCultureAsync("ar", () => service.GetAsync(failed.Id));
        failedEn.Error!.Code.Should().Be(ErrorCodes.AiTimeout);
        failedAr.Error!.Code.Should().Be(ErrorCodes.AiTimeout);
        failedEn.Error.Message.Should().NotBe(failedAr.Error.Message);
    }

    [Fact]
    public async Task ListAsync_excludes_cancelled_and_orders_newest_first()
    {
        var connectionString = await _fixture.CreateMigratedDatabaseAsync();
        var user = await SeedUserAsync(connectionString, "list@example.com");

        var first = Scan.Create(user.Id, InputType.Text, "1", null, Now, Now.AddSeconds(28));
        var second = Scan.Create(user.Id, InputType.Text, "2", null, Now.AddSeconds(10), Now.AddSeconds(38));
        var cancelled = Scan.Create(user.Id, InputType.Text, "3", null, Now.AddSeconds(20), Now.AddSeconds(48));
        cancelled.Cancel();

        await using (var write = SqlServerFixture.CreateContext(connectionString))
        {
            write.Scans.AddRange(first, second, cancelled);
            await write.SaveChangesAsync();
        }

        await using var read = SqlServerFixture.CreateContext(connectionString);
        var page = await CreateService(read, user.Id).ListAsync(new PageQuery(1, 20));

        page.Total.Should().Be(2);
        page.Items.Select(x => x.Id).Should().Equal(second.Id, first.Id);
    }

    [Fact]
    public async Task CancelAsync_cancels_pending_is_idempotent_on_cancelled_and_conflicts_on_completed_or_failed()
    {
        var connectionString = await _fixture.CreateMigratedDatabaseAsync();
        var user = await SeedUserAsync(connectionString, "cancel@example.com");

        Guid scanId;
        await using (var ctx = SqlServerFixture.CreateContext(connectionString))
        {
            scanId = (await CreateService(ctx, user.Id).CreateAsync(new CreateScanRequest(InputType.Text, "cancel me"))).Id;
        }

        // First cancel succeeds and clears content + cancels job.
        await using (var ctx = SqlServerFixture.CreateContext(connectionString))
        {
            var cancelled = await CreateService(ctx, user.Id).CancelAsync(scanId);
            cancelled.Status.Should().Be(ScanStatus.Cancelled);
        }

        // Second cancel is idempotent (200).
        await using (var ctx = SqlServerFixture.CreateContext(connectionString))
        {
            var again = await CreateService(ctx, user.Id).CancelAsync(scanId);
            again.Status.Should().Be(ScanStatus.Cancelled);
        }

        await using (var verify = SqlServerFixture.CreateContext(connectionString))
        {
            var stored = await verify.Scans.Include(x => x.Job).SingleAsync(x => x.Id == scanId);
            stored.Content.Should().BeNull();
            stored.Job!.State.Should().Be(JobState.Cancelled);
        }

        // Completed and Failed return 409 Conflict.
        var completed = Scan.Create(user.Id, InputType.Text, "done", null, Now, Now.AddSeconds(28));
        completed.StartProcessing();
        completed.Complete(Now.AddSeconds(5));

        var failed = Scan.Create(user.Id, InputType.Text, "err", null, Now, Now.AddSeconds(28));
        failed.Fail(ErrorCodes.AiUnavailable);

        await using (var write = SqlServerFixture.CreateContext(connectionString))
        {
            write.Scans.AddRange(completed, failed);
            await write.SaveChangesAsync();
        }

        await using (var ctx = SqlServerFixture.CreateContext(connectionString))
        {
            var service = CreateService(ctx, user.Id);
            Func<Task> cancelCompleted = () => service.CancelAsync(completed.Id);
            Func<Task> cancelFailed = () => service.CancelAsync(failed.Id);

            await cancelCompleted.Should().ThrowAsync<ConflictException>();
            await cancelFailed.Should().ThrowAsync<ConflictException>();
        }
    }

    [Fact]
    public async Task DeleteAsync_removes_scan_and_job_and_rejects_non_owner()
    {
        var connectionString = await _fixture.CreateMigratedDatabaseAsync();
        var owner = await SeedUserAsync(connectionString, "del-owner@example.com");
        var other = await SeedUserAsync(connectionString, "del-other@example.com");

        Guid scanId;
        await using (var ctx = SqlServerFixture.CreateContext(connectionString))
        {
            scanId = (await CreateService(ctx, owner.Id).CreateAsync(new CreateScanRequest(InputType.Text, "delete me"))).Id;
        }

        await using (var ctx = SqlServerFixture.CreateContext(connectionString))
        {
            Func<Task> act = () => CreateService(ctx, other.Id).DeleteAsync(scanId);
            await act.Should().ThrowAsync<NotFoundException>();
        }

        await using (var ctx = SqlServerFixture.CreateContext(connectionString))
        {
            await CreateService(ctx, owner.Id).DeleteAsync(scanId);
        }

        await using (var verify = SqlServerFixture.CreateContext(connectionString))
        {
            (await verify.Scans.AnyAsync(x => x.Id == scanId)).Should().BeFalse();
            (await verify.ScanJobs.AnyAsync(x => x.ScanId == scanId)).Should().BeFalse();
        }
    }

    private sealed class StubCurrentUser(Guid userId) : ICurrentUser
    {
        public Guid? UserId => userId;

        public Guid? SessionId => Guid.NewGuid();

        public UserRole? Role => UserRole.User;

        public bool IsAuthenticated => true;

        public bool IsReviewer => false;

        public bool IsAdmin => false;
    }

    private sealed class StubClock(DateTime utcNow) : IClock
    {
        public DateTime UtcNow => utcNow;
    }
}
