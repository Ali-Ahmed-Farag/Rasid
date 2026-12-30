using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.Logging.Abstractions;
using Rasid.Api.IntegrationTests.Fixtures;
using Rasid.Api.IntegrationTests.TestSupport;
using Rasid.Application.Interfaces;
using Rasid.Application.Services;
using Rasid.Application.Validators;
using Rasid.Domain.Entities;
using Rasid.Domain.Enums;
using Rasid.Infrastructure.Push;

namespace Rasid.Api.IntegrationTests;

public sealed class AlertPushTests : IClassFixture<SqlServerFixture>
{
    private static readonly DateTime Now = new(2026, 12, 27, 10, 0, 0, DateTimeKind.Utc);

    private readonly SqlServerFixture _fixture;

    public AlertPushTests(SqlServerFixture fixture)
    {
        _fixture = fixture;
    }

    private sealed class FakeSender : IPushSender
    {
        public bool IsEnabled { get; init; } = true;

        public List<(Guid AlertId, string Title, int Count)> Batches { get; } = [];

        public Func<IReadOnlyList<string>, PushResult> Reply { get; init; } =
            tokens => new PushResult(tokens.Count, 0, []);

        public Task<PushResult> SendAlertAsync(
            Guid alertId,
            string title,
            IReadOnlyList<string> tokens,
            CancellationToken cancellationToken = default)
        {
            Batches.Add((alertId, title, tokens.Count));

            return Task.FromResult(Reply(tokens));
        }
    }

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

    private static Alert NewAlert(string title, DateTime startsAt, DateTime? endsAt = null) =>
        Alert.Create(title, "Details", startsAt, endsAt, Guid.NewGuid(), startsAt);

    private async Task<string> SeedAsync(int devices, params Alert[] alerts)
    {
        var connection = await _fixture.CreateMigratedDatabaseAsync();
        await using var db = SqlServerFixture.CreateContext(connection);
        var user = User.CreateWithRole("push@example.com", "Ali", "hash", UserRole.User, Now);
        db.Users.Add(user);

        for (var i = 0; i < devices; i++)
        {
            db.Devices.Add(Device.Create(user.Id, DevicePlatform.Android, $"token-{i}", Now));
        }

        db.Alerts.AddRange(alerts);
        await db.SaveChangesAsync();

        return connection;
    }

    private static async Task<PushRunResult> PublishAsync(string connection, IPushSender sender)
    {
        await using var db = SqlServerFixture.CreateContext(connection);

        return await new AlertPushService(db, new FakeClock(Now), sender).PublishDueAsync();
    }

    private static async Task<string[]> HandledAsync(string connection)
    {
        await using var db = SqlServerFixture.CreateContext(connection);

        return await db.Alerts.IgnoreQueryFilters()
            .Where(x => x.PushSentAt != null)
            .OrderBy(x => x.Title)
            .Select(x => x.Title)
            .ToArrayAsync();
    }

    [Fact]
    public async Task A_due_alert_is_sent_once_in_batches()
    {
        var alert = NewAlert("due", Now.AddMinutes(-1));
        var connection = await SeedAsync(501, alert);
        var sender = new FakeSender();

        var first = await PublishAsync(connection, sender);
        await PublishAsync(connection, sender);

        sender.Batches.Should().Equal((alert.Id, "due", 500), (alert.Id, "due", 1));
        first.Sent.Should().Be(501);
    }

    [Fact]
    public async Task Ended_and_old_alerts_are_marked_and_not_sent()
    {
        var deleted = NewAlert("deleted", Now.AddMinutes(-1));
        deleted.Delete(Now);
        var connection = await SeedAsync(
            1,
            NewAlert("ended", Now.AddHours(-2), Now),
            NewAlert("old", Now.AddHours(-25)),
            NewAlert("scheduled", Now.AddMinutes(1)),
            deleted);
        var sender = new FakeSender();

        await PublishAsync(connection, sender);

        sender.Batches.Should().BeEmpty();
        (await HandledAsync(connection)).Should().Equal("ended", "old");
    }

    [Fact]
    public async Task Nothing_is_touched_while_push_is_disabled()
    {
        var connection = await SeedAsync(1, NewAlert("due", Now), NewAlert("old", Now.AddDays(-3)));
        var sender = new FakeSender { IsEnabled = false };

        await PublishAsync(connection, sender);

        sender.Batches.Should().BeEmpty();
        (await HandledAsync(connection)).Should().BeEmpty();
    }

    [Fact]
    public async Task Dead_tokens_are_removed()
    {
        var connection = await SeedAsync(3, NewAlert("due", Now));
        var sender = new FakeSender { Reply = _ => new PushResult(2, 1, ["token-1"]) };

        var result = await PublishAsync(connection, sender);

        result.Removed.Should().Be(1);
        await using var db = SqlServerFixture.CreateContext(connection);
        (await db.Devices.Select(x => x.Token).OrderBy(x => x).ToListAsync()).Should().Equal("token-0", "token-2");
    }

    [Fact]
    public async Task A_dropped_batch_is_counted_and_not_retried()
    {
        var connection = await SeedAsync(2, NewAlert("due", Now));
        var sender = new FakeSender { Reply = _ => throw new HttpRequestException("offline") };

        var result = await PublishAsync(connection, sender);
        await PublishAsync(connection, sender);

        result.Should().Be(new PushRunResult(0, 2, 1, 0));
        sender.Batches.Should().ContainSingle();
    }

    [Fact]
    public async Task A_deletion_still_succeeds_when_the_alert_is_pushed_meanwhile()
    {
        var alert = NewAlert("due", Now);
        var connection = await SeedAsync(1, alert);
        await using var db = SqlServerFixture.CreateContext(connection);
        var clock = new FakeClock(Now);
        var service = new AlertService(
            db,
            new TestCurrentUser { UserId = Guid.NewGuid(), Role = UserRole.Reviewer },
            clock,
            new HookedAuditLogger(new AuditLogger(db, clock), () => PublishAsync(connection, new FakeSender())),
            new CreateAlertRequestValidator(clock),
            new PageQueryValidator());

        await service.DeleteAsync(alert.Id);

        await using var check = SqlServerFixture.CreateContext(connection);
        var saved = await check.Alerts.IgnoreQueryFilters().SingleAsync();
        saved.DeletedAt.Should().NotBeNull();
        saved.PushSentAt.Should().NotBeNull();
        (await check.AuditLogs.CountAsync()).Should().Be(1);
    }

    [Theory]
    [InlineData(null, null)]
    [InlineData("project", "no-such-file.json")]
    public void Push_is_disabled_without_usable_settings(string? projectId, string? path)
    {
        var configuration = new ConfigurationBuilder()
            .AddInMemoryCollection(new Dictionary<string, string?>
            {
                ["RASID_FCM_PROJECT_ID"] = projectId,
                ["RASID_FCM_CREDENTIALS_PATH"] = path,
            })
            .Build();

        new FcmPushSender(configuration, NullLogger<FcmPushSender>.Instance).IsEnabled.Should().BeFalse();
    }
}
