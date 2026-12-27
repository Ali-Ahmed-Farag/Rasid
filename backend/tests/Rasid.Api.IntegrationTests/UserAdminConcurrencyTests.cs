using System.Data;
using System.Data.Common;
using Microsoft.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore.Diagnostics;
using Rasid.Api.IntegrationTests.Fixtures;
using Rasid.Api.IntegrationTests.TestSupport;
using Rasid.Application.Common.Exceptions;
using Rasid.Application.DTOs.Admin;
using Rasid.Application.DTOs.Users;
using Rasid.Application.Interfaces;
using Rasid.Application.Services;
using Rasid.Application.Validators;
using Rasid.Domain.Entities;
using Rasid.Domain.Enums;
using Rasid.Infrastructure.Persistence;

namespace Rasid.Api.IntegrationTests;

public sealed class UserAdminConcurrencyTests : IClassFixture<SqlServerFixture>
{
    private static readonly DateTime Now = new(2026, 12, 27, 10, 0, 0, DateTimeKind.Utc);

    private readonly SqlServerFixture _fixture;

    public UserAdminConcurrencyTests(SqlServerFixture fixture)
    {
        _fixture = fixture;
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

    /// <summary>Records each isolation level and runs a hook before the first transaction starts.</summary>
    private sealed class BeforeTransaction(Func<Task> hook) : DbTransactionInterceptor
    {
        private Func<Task>? _hook = hook;

        public List<IsolationLevel> Levels { get; } = [];

        public override async ValueTask<InterceptionResult<DbTransaction>> TransactionStartingAsync(
            DbConnection connection,
            TransactionStartingEventData eventData,
            InterceptionResult<DbTransaction> result,
            CancellationToken cancellationToken = default)
        {
            Levels.Add(eventData.IsolationLevel);
            var once = _hook;
            _hook = null;

            if (once is not null)
            {
                await once();
            }

            return result;
        }
    }

    private static async Task<Guid> AddUserAsync(string connection, UserRole role)
    {
        var user = User.CreateWithRole($"{Guid.NewGuid():N}@example.com", "Ali", "hash", role, Now);

        await using var db = SqlServerFixture.CreateContext(connection);
        db.Users.Add(user);
        await db.SaveChangesAsync();

        return user.Id;
    }

    private static IAuditLogger Audit(AppDbContext db, Action? beforeSave)
    {
        IAuditLogger audit = new AuditLogger(db, new FakeClock(Now));

        return beforeSave is null ? audit : new HookedAuditLogger(audit, beforeSave);
    }

    private static async Task<bool> TryDemoteAsync(string connection, Guid actorId, Guid targetId, Action beforeSave)
    {
        await using var db = SqlServerFixture.CreateContext(connection);
        var service = new UserAdminService(
            db,
            new TestCurrentUser { UserId = actorId, Role = UserRole.Admin },
            new FakeClock(Now),
            Audit(db, beforeSave),
            new ChangeRoleRequestValidator(),
            new PageQueryValidator());

        try
        {
            await service.ChangeRoleAsync(targetId, new ChangeRoleRequest(UserRole.User));
            return true;
        }
        catch (ConflictException)
        {
            return false;
        }
    }

    // These users have no scans, so the file store is never used.
    private static UserDataDeletionService Deletion(AppDbContext db, Guid userId, Action? beforeSave = null) => new(
        db,
        new TestCurrentUser { UserId = userId, Role = UserRole.User },
        new FakeClock(Now),
        TestFiles.CreateStore(Path.Combine(Path.GetTempPath(), "rasid-tests-unused")),
        Audit(db, beforeSave),
        new DeleteMyDataRequestValidator());

    private static async Task<bool> TryDeleteAsync(string connection, Guid userId, Action beforeSave)
    {
        await using var db = SqlServerFixture.CreateContext(connection);

        try
        {
            await Deletion(db, userId, beforeSave).DeleteAsync(new DeleteMyDataRequest(true));
            return true;
        }
        catch (ConflictException)
        {
            return false;
        }
    }

    private static async Task<int> AdminCountAsync(string connection)
    {
        await using var db = SqlServerFixture.CreateContext(connection);

        return await db.Users.CountAsync(x => x.Role == UserRole.Admin);
    }

    [Fact]
    public async Task Two_admins_demoting_each_other_leave_one_admin()
    {
        var connection = await _fixture.CreateMigratedDatabaseAsync();
        var first = await AddUserAsync(connection, UserRole.Admin);
        var second = await AddUserAsync(connection, UserRole.Admin);
        using var barrier = new Barrier(2);
        var met = 0;

        void WaitForBoth()
        {
            if (barrier.SignalAndWait(TimeSpan.FromSeconds(10)))
            {
                Interlocked.Increment(ref met);
            }
        }

        var results = await Task.WhenAll(
            Task.Run(() => TryDemoteAsync(connection, first, second, WaitForBoth)),
            Task.Run(() => TryDemoteAsync(connection, second, first, WaitForBoth)));

        met.Should().Be(2);
        results.Should().BeEquivalentTo(new[] { true, false });
        (await AdminCountAsync(connection)).Should().Be(1);
    }

    [Fact]
    public async Task A_deletion_and_a_demotion_at_the_same_time_leave_one_admin()
    {
        var connection = await _fixture.CreateMigratedDatabaseAsync();
        var first = await AddUserAsync(connection, UserRole.Admin);
        var second = await AddUserAsync(connection, UserRole.Admin);
        using var barrier = new Barrier(2);
        var met = 0;

        void WaitForBoth()
        {
            if (barrier.SignalAndWait(TimeSpan.FromSeconds(10)))
            {
                Interlocked.Increment(ref met);
            }
        }

        var results = await Task.WhenAll(
            Task.Run(() => TryDeleteAsync(connection, first, WaitForBoth)),
            Task.Run(() => TryDemoteAsync(connection, first, second, WaitForBoth)));

        met.Should().Be(2);
        results.Should().BeEquivalentTo(new[] { true, false });
        (await AdminCountAsync(connection)).Should().Be(1);
    }

    [Theory]
    [InlineData(true)]
    [InlineData(false)]
    public async Task A_user_promoted_during_the_deletion_is_checked_as_an_admin(bool anotherAdmin)
    {
        var connection = await _fixture.CreateMigratedDatabaseAsync();
        var userId = await AddUserAsync(connection, UserRole.User);

        if (anotherAdmin)
        {
            await AddUserAsync(connection, UserRole.Admin);
        }

        var interceptor = new BeforeTransaction(async () =>
        {
            await using var other = SqlServerFixture.CreateContext(connection);
            (await other.Users.SingleAsync(x => x.Id == userId)).ChangeRole(UserRole.Admin, Now);
            await other.SaveChangesAsync();
        });
        var options = new DbContextOptionsBuilder<AppDbContext>()
            .UseSqlServer(connection)
            .AddInterceptors(interceptor)
            .Options;

        await using var db = new AppDbContext(options);
        var act = () => Deletion(db, userId).DeleteAsync(new DeleteMyDataRequest(true));

        if (anotherAdmin)
        {
            await act.Should().NotThrowAsync();
        }
        else
        {
            await act.Should().ThrowAsync<ConflictException>();
        }

        interceptor.Levels.Should().Equal(IsolationLevel.ReadCommitted, IsolationLevel.Serializable);
        (await AdminCountAsync(connection)).Should().Be(1);
    }
}
