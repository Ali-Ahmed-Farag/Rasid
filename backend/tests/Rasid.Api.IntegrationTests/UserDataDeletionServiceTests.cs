using Microsoft.EntityFrameworkCore;
using Rasid.Api.IntegrationTests.Fixtures;
using Rasid.Api.IntegrationTests.TestSupport;
using Rasid.Application.Common;
using Rasid.Application.Common.Exceptions;
using Rasid.Application.DTOs.Users;
using Rasid.Application.Interfaces;
using Rasid.Application.Services;
using Rasid.Application.Validators;
using Rasid.Domain.Entities;
using Rasid.Domain.Enums;
using Rasid.Infrastructure.Images;
using Rasid.Infrastructure.Persistence;

namespace Rasid.Api.IntegrationTests;

public sealed class UserDataDeletionServiceTests : IClassFixture<SqlServerFixture>, IDisposable
{
    private static readonly DateTime Now = new(2026, 12, 24, 10, 0, 0, DateTimeKind.Utc);

    private readonly SqlServerFixture _fixture;
    private readonly string _directory = Path.Combine(Path.GetTempPath(), "rasid-tests-" + Guid.NewGuid().ToString("N"));
    private readonly TempFileStore _files;

    public UserDataDeletionServiceTests(SqlServerFixture fixture)
    {
        _fixture = fixture;
        _files = TestFiles.CreateStore(_directory);
    }

    public void Dispose()
    {
        if (Directory.Exists(_directory))
        {
            Directory.Delete(_directory, true);
        }
    }

    /// <summary>Runs a hook once, after everything was read and before it is saved.</summary>
    private sealed class HookedAuditLogger(IAuditLogger inner, Action hook) : IAuditLogger
    {
        private Action? _hook = hook;

        public Task LogAsync(
            Guid actorId,
            string action,
            string? targetType = null,
            string? targetId = null,
            CancellationToken cancellationToken = default)
        {
            var once = _hook;
            _hook = null;
            once?.Invoke();

            return inner.LogAsync(actorId, action, targetType, targetId, cancellationToken);
        }
    }

    private UserDataDeletionService Service(AppDbContext db, Guid userId, Action? beforeSave = null)
    {
        IAuditLogger audit = new AuditLogger(db, new FakeClock(Now));

        return new UserDataDeletionService(
            db,
            new TestCurrentUser { UserId = userId, Role = UserRole.User },
            new FakeClock(Now),
            _files,
            beforeSave is null ? audit : new HookedAuditLogger(audit, beforeSave),
            new DeleteMyDataRequestValidator());
    }

    private static async Task<Guid> AddUserAsync(string connection, UserRole role = UserRole.User)
    {
        var user = User.CreateWithRole($"{Guid.NewGuid():N}@example.com", "Ali", "hash", role, Now);

        await using var db = SqlServerFixture.CreateContext(connection);
        db.Users.Add(user);
        await db.SaveChangesAsync();

        return user.Id;
    }

    private static Report NewReport(Guid userId, Guid? scanId = null) =>
        Report.Create(userId, scanId, "some report text", Category.Scam, null, true, Now);

    private static RefreshToken NewToken(Guid userId, Guid sessionId, bool revoked = false)
    {
        var token = RefreshToken.Create(userId, sessionId, $"{Guid.NewGuid():N}{Guid.NewGuid():N}", null, Now);

        if (revoked)
        {
            token.Revoke(Now);
        }

        return token;
    }

    [Fact]
    public async Task It_deletes_the_user_data_and_keeps_ingested_reports_and_others()
    {
        var connection = await _fixture.CreateMigratedDatabaseAsync();
        var userId = await AddUserAsync(connection);
        var otherId = await AddUserAsync(connection);
        var fileRef = await _files.SaveAsync(new MemoryStream([1, 2, 3]), CancellationToken.None);
        Guid ingestedId;
        Guid otherReportId;

        await using (var db = SqlServerFixture.CreateContext(connection))
        {
            var text = Scan.Create(userId, InputType.Text, "some content", null, Now, Now.AddSeconds(30));
            var image = Scan.Create(userId, InputType.Image, null, fileRef, Now, Now.AddSeconds(80));
            image.StartProcessing();
            db.Scans.AddRange(text, image);
            db.ScanJobs.Add(ScanJob.Create(image.Id, fileRef, Now));

            var pending = NewReport(userId, text.Id);
            var rejected = NewReport(userId);
            var accepted = NewReport(userId);
            var ingested = NewReport(userId);
            var others = NewReport(otherId);
            db.Reports.AddRange(pending, rejected, accepted, ingested, others);
            db.ReviewDecisions.Add(rejected.Reject(Guid.NewGuid(), Now));
            db.ReviewDecisions.Add(accepted.Accept(Guid.NewGuid(), null, null, Now));
            db.ReviewDecisions.Add(ingested.Accept(Guid.NewGuid(), null, null, Now));
            ingested.MarkIngested("ds-1");
            ingestedId = ingested.Id;
            otherReportId = others.Id;

            var first = Guid.NewGuid();
            db.RefreshTokens.AddRange(
                NewToken(userId, first, revoked: true),
                NewToken(userId, first),
                NewToken(userId, Guid.NewGuid()),
                NewToken(userId, Guid.NewGuid(), revoked: true),
                NewToken(otherId, Guid.NewGuid()));

            await db.SaveChangesAsync();
        }

        await using (var db = SqlServerFixture.CreateContext(connection))
        {
            var result = await Service(db, userId).DeleteAsync(new DeleteMyDataRequest(true));

            result.Deleted.Should().BeTrue();
            result.DeletedCounts.Should().Be(new DeletedCountsDto(2, 3, 0, 2));
        }

        await using var check = SqlServerFixture.CreateContext(connection);
        (await check.Users.Select(x => x.Id).ToListAsync()).Should().Equal(otherId);
        (await check.Scans.AnyAsync()).Should().BeFalse();
        (await check.ScanJobs.AnyAsync()).Should().BeFalse();
        (await check.Reports.Select(x => x.Id).ToListAsync())
            .Should().BeEquivalentTo(new[] { ingestedId, otherReportId });
        (await check.RefreshTokens.Select(x => x.UserId).ToListAsync()).Should().Equal(otherId);
        var audit = await check.AuditLogs.SingleAsync();
        audit.Action.Should().Be(AuditActions.UserDeleteData);
        audit.ActorId.Should().Be(userId);
        audit.TargetId.Should().BeNull();
        Directory.GetFiles(_directory).Should().BeEmpty();
    }

    [Fact]
    public async Task The_last_admin_cannot_be_deleted()
    {
        var connection = await _fixture.CreateMigratedDatabaseAsync();
        var adminId = await AddUserAsync(connection, UserRole.Admin);

        await using var db = SqlServerFixture.CreateContext(connection);
        var act = () => Service(db, adminId).DeleteAsync(new DeleteMyDataRequest(true));

        await act.Should().ThrowAsync<ConflictException>();
        (await db.Users.AnyAsync(x => x.Id == adminId)).Should().BeTrue();
        (await db.AuditLogs.AnyAsync()).Should().BeFalse();
    }

    [Fact]
    public async Task An_admin_with_another_active_admin_can_be_deleted()
    {
        var connection = await _fixture.CreateMigratedDatabaseAsync();
        var adminId = await AddUserAsync(connection, UserRole.Admin);
        await AddUserAsync(connection, UserRole.Admin);

        await using var db = SqlServerFixture.CreateContext(connection);
        var result = await Service(db, adminId).DeleteAsync(new DeleteMyDataRequest(true));

        result.Deleted.Should().BeTrue();
    }

    [Fact]
    public async Task Two_admins_deleting_at_the_same_time_leave_one_admin()
    {
        var connection = await _fixture.CreateMigratedDatabaseAsync();
        var firstId = await AddUserAsync(connection, UserRole.Admin);
        var secondId = await AddUserAsync(connection, UserRole.Admin);

        // Both have read the other admin before either of them saves.
        using var barrier = new Barrier(2);
        var met = 0;

        void WaitForBoth()
        {
            if (barrier.SignalAndWait(TimeSpan.FromSeconds(10)))
            {
                Interlocked.Increment(ref met);
            }
        }

        async Task<bool> TryDeleteAsync(Guid adminId)
        {
            await using var db = SqlServerFixture.CreateContext(connection);

            try
            {
                await Service(db, adminId, WaitForBoth).DeleteAsync(new DeleteMyDataRequest(true));
                return true;
            }
            catch (ConflictException)
            {
                return false;
            }
        }

        var results = await Task.WhenAll(
            Task.Run(() => TryDeleteAsync(firstId)),
            Task.Run(() => TryDeleteAsync(secondId)));

        met.Should().Be(2);
        results.Should().BeEquivalentTo(new[] { true, false });

        await using var check = SqlServerFixture.CreateContext(connection);
        (await check.Users.CountAsync(x => x.Role == UserRole.Admin)).Should().Be(1);
        (await check.AuditLogs.CountAsync()).Should().Be(1);
    }

    [Fact]
    public async Task Without_confirmation_nothing_is_deleted()
    {
        var connection = await _fixture.CreateMigratedDatabaseAsync();
        var userId = await AddUserAsync(connection);

        await using var db = SqlServerFixture.CreateContext(connection);
        var act = () => Service(db, userId).DeleteAsync(new DeleteMyDataRequest(false));

        await act.Should().ThrowAsync<ValidationFailedException>();
        (await db.Users.AnyAsync(x => x.Id == userId)).Should().BeTrue();
    }

    [Fact]
    public async Task A_report_ingested_during_the_deletion_is_kept()
    {
        var connection = await _fixture.CreateMigratedDatabaseAsync();
        var userId = await AddUserAsync(connection);
        Guid reportId;

        await using (var db = SqlServerFixture.CreateContext(connection))
        {
            var report = NewReport(userId);
            db.Reports.Add(report);
            db.ReviewDecisions.Add(report.Accept(Guid.NewGuid(), null, null, Now));
            await db.SaveChangesAsync();
            reportId = report.Id;
        }

        void Ingest()
        {
            using var other = SqlServerFixture.CreateContext(connection);
            other.Reports.Single(x => x.Id == reportId).MarkIngested("ds-1");
            other.SaveChanges();
        }

        await using (var db = SqlServerFixture.CreateContext(connection))
        {
            var result = await Service(db, userId, Ingest).DeleteAsync(new DeleteMyDataRequest(true));

            result.DeletedCounts.Reports.Should().Be(0);
        }

        await using var check = SqlServerFixture.CreateContext(connection);
        (await check.Reports.SingleAsync()).UserId.Should().BeNull();
        (await check.Users.AnyAsync()).Should().BeFalse();
        (await check.AuditLogs.CountAsync()).Should().Be(1);
    }
}
