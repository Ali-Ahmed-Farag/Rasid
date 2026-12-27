using Microsoft.EntityFrameworkCore;
using Rasid.Api.IntegrationTests.Fixtures;
using Rasid.Api.IntegrationTests.TestSupport;
using Rasid.Application.DTOs.Users;
using Rasid.Application.Interfaces;
using Rasid.Application.Services;
using Rasid.Application.Validators;
using Rasid.Domain.Entities;
using Rasid.Domain.Enums;

namespace Rasid.Api.IntegrationTests;

public sealed class DeviceDeletionConcurrencyTests : IClassFixture<SqlServerFixture>
{
    private static readonly DateTime Now = new(2026, 12, 27, 10, 0, 0, DateTimeKind.Utc);

    private readonly SqlServerFixture _fixture;

    public DeviceDeletionConcurrencyTests(SqlServerFixture fixture)
    {
        _fixture = fixture;
    }

    /// <summary>Runs a hook once, after everything was read and before it is saved.</summary>
    private sealed class HookedAuditLogger(IAuditLogger inner, Func<Task> hook) : IAuditLogger
    {
        private Func<Task>? _hook = hook;

        public async Task LogAsync(
            Guid actorId,
            string action,
            string? targetType = null,
            string? targetId = null,
            CancellationToken cancellationToken = default)
        {
            var once = _hook;
            _hook = null;

            if (once is not null)
            {
                await once();
            }

            await inner.LogAsync(actorId, action, targetType, targetId, cancellationToken);
        }
    }

    [Fact]
    public async Task A_device_that_moves_during_the_deletion_stays_with_its_new_user()
    {
        var connection = await _fixture.CreateMigratedDatabaseAsync();
        var leaving = User.CreateWithRole("leaving@example.com", "Ali", "hash", UserRole.User, Now);
        var staying = User.CreateWithRole("staying@example.com", "Mona", "hash", UserRole.User, Now);
        var device = Device.Create(leaving.Id, DevicePlatform.Android, "token", Now);

        await using (var seed = SqlServerFixture.CreateContext(connection))
        {
            seed.Users.AddRange(leaving, staying);
            seed.Devices.Add(device);
            await seed.SaveChangesAsync();
        }

        async Task MoveAsync()
        {
            await using var other = SqlServerFixture.CreateContext(connection);
            (await other.Devices.SingleAsync()).Register(staying.Id, Now);
            await other.SaveChangesAsync();
        }

        await using var db = SqlServerFixture.CreateContext(connection);
        var clock = new FakeClock(Now);
        var service = new UserDataDeletionService(
            db,
            new TestCurrentUser { UserId = leaving.Id, Role = UserRole.User },
            clock,
            TestFiles.CreateStore(Path.Combine(Path.GetTempPath(), "rasid-tests-unused")),
            new HookedAuditLogger(new AuditLogger(db, clock), MoveAsync),
            new DeleteMyDataRequestValidator());

        var response = await service.DeleteAsync(new DeleteMyDataRequest(true));

        response.DeletedCounts.Devices.Should().Be(0);
        await using var check = SqlServerFixture.CreateContext(connection);
        (await check.Devices.SingleAsync()).UserId.Should().Be(staying.Id);
    }
}
