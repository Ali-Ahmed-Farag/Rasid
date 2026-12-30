using System.Net;
using System.Net.Http.Headers;
using System.Net.Http.Json;
using System.Text.Json;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.DependencyInjection;
using Rasid.Api.IntegrationTests.Fixtures;
using Rasid.Api.IntegrationTests.TestSupport;
using Rasid.Application.Common;
using Rasid.Application.Common.Exceptions;
using Rasid.Application.DTOs.Auth;
using Rasid.Application.Interfaces;
using Rasid.Application.Services;
using Rasid.Application.Validators;
using Rasid.Domain.Entities;
using Rasid.Domain.Enums;

namespace Rasid.Api.IntegrationTests;

[Collection(SqlServerCollection.Name)]
public sealed class AlertsApiTests
{
    private const string Password = "Passw0rdX";
    private const string Url = "/api/alerts";
    private const string AdminUrl = "/api/admin/alerts";

    private readonly SqlServerFixture _fixture;

    public AlertsApiTests(SqlServerFixture fixture)
    {
        _fixture = fixture;
    }

    /// <summary>Runs a hook once, after the alert was read and before it is saved.</summary>
    private sealed class HookedAuditLogger(IAuditLogger inner, Func<Task> hook) : IAuditLogger
    {
        public async Task LogAsync(
            Guid actorId,
            string action,
            string? targetType = null,
            string? targetId = null,
            CancellationToken cancellationToken = default)
        {
            await hook();
            await inner.LogAsync(actorId, action, targetType, targetId, cancellationToken);
        }
    }

    private async Task<AuthApiFactory> FactoryAsync() => new(await _fixture.CreateMigratedDatabaseAsync());

    private static async Task<HttpClient> ClientAsync(AuthApiFactory factory, UserRole role)
    {
        var email = $"{Guid.NewGuid():N}@example.com";

        using (var scope = factory.Services.CreateScope())
        {
            var db = scope.ServiceProvider.GetRequiredService<IAppDbContext>();
            var passwords = scope.ServiceProvider.GetRequiredService<IPasswordService>();
            db.Users.Add(User.CreateWithRole(email, "Test", passwords.Hash(Password), role, DateTime.UtcNow));
            await db.SaveChangesAsync();
        }

        var client = factory.CreateClient();
        var login = await client.PostAsJsonAsync("/api/auth/login", new LoginRequest(email, Password));
        var token = (await JsonAsync(login)).GetProperty("accessToken").GetString();
        client.DefaultRequestHeaders.Authorization = new AuthenticationHeaderValue("Bearer", token);

        return client;
    }

    private static async Task<JsonElement> JsonAsync(HttpResponseMessage response) =>
        await response.Content.ReadFromJsonAsync<JsonElement>();

    private static string Iso(DateTime value) => value.ToString("yyyy-MM-ddTHH:mm:ssZ");

    private static async Task<Guid> CreateAsync(
        HttpClient reviewer,
        string title,
        DateTime? startsAt = null,
        DateTime? endsAt = null)
    {
        var response = await reviewer.PostAsJsonAsync(AdminUrl, new
        {
            title,
            description = "Details",
            startsAt = startsAt is { } start ? Iso(start) : null,
            endsAt = endsAt is { } end ? Iso(end) : null,
        });
        response.StatusCode.Should().Be(HttpStatusCode.Created);

        return (await JsonAsync(response)).GetProperty("id").GetGuid();
    }

    private static async Task AddAsync(AuthApiFactory factory, string title, DateTime startsAt, DateTime? endsAt)
    {
        using var scope = factory.Services.CreateScope();
        var db = scope.ServiceProvider.GetRequiredService<IAppDbContext>();
        db.Alerts.Add(Alert.Create(title, "Details", startsAt, endsAt, Guid.NewGuid(), startsAt));
        await db.SaveChangesAsync();
    }

    [Fact]
    public async Task Anyone_sees_only_active_alerts_latest_start_first()
    {
        await using var factory = await FactoryAsync();
        var now = DateTime.UtcNow;
        await AddAsync(factory, "older", now.AddDays(-2), null);
        await AddAsync(factory, "newer", now.AddDays(-1), now.AddDays(1));
        await AddAsync(factory, "ended", now.AddDays(-3), now.AddMinutes(-1));
        await AddAsync(factory, "scheduled", now.AddDays(1), null);

        var body = await factory.CreateClient().GetFromJsonAsync<JsonElement>(Url);

        body.GetProperty("total").GetInt32().Should().Be(2);
        var items = body.GetProperty("items").EnumerateArray().ToArray();
        items.Select(x => x.GetProperty("title").GetString()).Should().Equal("newer", "older");
        items[0].EnumerateObject().Select(x => x.Name).Should()
            .BeEquivalentTo("id", "title", "description", "startsAt", "endsAt", "createdAt");
        items[0].GetProperty("startsAt").GetString().Should().EndWith("Z");
    }

    [Fact]
    public async Task A_started_alert_can_be_opened_and_a_scheduled_one_cannot()
    {
        await using var factory = await FactoryAsync();
        var reviewer = await ClientAsync(factory, UserRole.Reviewer);
        var anyone = factory.CreateClient();
        var started = await CreateAsync(reviewer, "started");
        var scheduled = await CreateAsync(reviewer, "scheduled", DateTime.UtcNow.AddDays(1));

        (await anyone.GetAsync($"{Url}/{started}")).StatusCode.Should().Be(HttpStatusCode.OK);
        (await anyone.GetAsync($"{Url}/{scheduled}")).StatusCode.Should().Be(HttpStatusCode.NotFound);
        (await anyone.GetAsync($"{Url}/{Guid.NewGuid()}")).StatusCode.Should().Be(HttpStatusCode.NotFound);
    }

    [Fact]
    public async Task An_offset_is_converted_to_utc()
    {
        await using var factory = await FactoryAsync();
        var reviewer = await ClientAsync(factory, UserRole.Reviewer);

        var response = await reviewer.PostAsJsonAsync(
            AdminUrl, new { title = "Offset", description = "Details", startsAt = "2026-12-01T10:00:00+02:00" });

        response.StatusCode.Should().Be(HttpStatusCode.Created);
        (await JsonAsync(response)).GetProperty("startsAt").GetString().Should().Be("2026-12-01T08:00:00Z");
    }

    [Theory]
    [InlineData("ab", "Details", null, null)]
    [InlineData("Title", "  ", null, null)]
    [InlineData("Title", "Details", "2026-12-01T10:00:00", null)]
    [InlineData("Title", "Details", null, "2099-01-01T10:00:00")]
    [InlineData("Title", "Details", null, "2020-01-01T00:00:00Z")]
    [InlineData("Title", "Details", "2099-01-02T00:00:00Z", "2099-01-01T00:00:00Z")]
    public async Task An_invalid_alert_is_400(string title, string description, string? startsAt, string? endsAt)
    {
        await using var factory = await FactoryAsync();
        var reviewer = await ClientAsync(factory, UserRole.Reviewer);

        var response = await reviewer.PostAsJsonAsync(AdminUrl, new { title, description, startsAt, endsAt });

        response.StatusCode.Should().Be(HttpStatusCode.BadRequest);
    }

    [Fact]
    public async Task A_deleted_alert_is_hidden_kept_and_audited()
    {
        await using var factory = await FactoryAsync();
        var reviewer = await ClientAsync(factory, UserRole.Reviewer);
        var id = await CreateAsync(reviewer, "wrong");

        (await reviewer.DeleteAsync($"{AdminUrl}/{id}")).StatusCode.Should().Be(HttpStatusCode.NoContent);
        (await reviewer.DeleteAsync($"{AdminUrl}/{id}")).StatusCode.Should().Be(HttpStatusCode.NotFound);
        (await factory.CreateClient().GetAsync($"{Url}/{id}")).StatusCode.Should().Be(HttpStatusCode.NotFound);

        using var scope = factory.Services.CreateScope();
        var db = scope.ServiceProvider.GetRequiredService<IAppDbContext>();
        (await db.Alerts.IgnoreQueryFilters().CountAsync(x => x.Id == id && x.DeletedAt != null)).Should().Be(1);
        (await db.AuditLogs.CountAsync(x => x.Action == AuditActions.AlertCreate)).Should().Be(1);
        (await db.AuditLogs.CountAsync(x => x.Action == AuditActions.AlertDelete)).Should().Be(1);
    }

    [Fact]
    public async Task A_deletion_that_loses_the_race_is_not_found_and_not_audited()
    {
        var connection = await _fixture.CreateMigratedDatabaseAsync();
        var now = DateTime.UtcNow;
        var alert = Alert.Create("Title", "Details", now, null, Guid.NewGuid(), now);

        await using (var seed = SqlServerFixture.CreateContext(connection))
        {
            seed.Alerts.Add(alert);
            await seed.SaveChangesAsync();
        }

        async Task DeleteFirstAsync()
        {
            await using var other = SqlServerFixture.CreateContext(connection);
            (await other.Alerts.SingleAsync(x => x.Id == alert.Id)).Delete(now);
            await other.SaveChangesAsync();
        }

        await using var db = SqlServerFixture.CreateContext(connection);
        var clock = new FakeClock(now);
        var service = new AlertService(
            db,
            new TestCurrentUser { UserId = Guid.NewGuid(), Role = UserRole.Reviewer },
            clock,
            new HookedAuditLogger(new AuditLogger(db, clock), DeleteFirstAsync),
            new CreateAlertRequestValidator(clock),
            new PageQueryValidator());

        await FluentActions.Awaiting(() => service.DeleteAsync(alert.Id)).Should().ThrowAsync<NotFoundException>();

        (await db.AuditLogs.CountAsync()).Should().Be(0);
    }

    [Theory]
    [InlineData(UserRole.User)]
    [InlineData(UserRole.Admin)]
    public async Task Only_reviewers_create_and_delete(UserRole role)
    {
        await using var factory = await FactoryAsync();
        var client = await ClientAsync(factory, role);
        var body = new { title = "Title", description = "Details" };

        (await factory.CreateClient().PostAsJsonAsync(AdminUrl, body))
            .StatusCode.Should().Be(HttpStatusCode.Unauthorized);
        (await client.PostAsJsonAsync(AdminUrl, body)).StatusCode.Should().Be(HttpStatusCode.Forbidden);
        (await client.DeleteAsync($"{AdminUrl}/{Guid.NewGuid()}")).StatusCode.Should().Be(HttpStatusCode.Forbidden);
    }
}
