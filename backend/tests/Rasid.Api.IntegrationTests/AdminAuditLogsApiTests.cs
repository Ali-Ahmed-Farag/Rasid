using System.Net;
using System.Net.Http.Headers;
using System.Net.Http.Json;
using System.Text.Json;
using Microsoft.Extensions.DependencyInjection;
using Rasid.Api.IntegrationTests.Fixtures;
using Rasid.Api.IntegrationTests.TestSupport;
using Rasid.Application.Common;
using Rasid.Application.DTOs.Auth;
using Rasid.Application.Interfaces;
using Rasid.Domain.Entities;
using Rasid.Domain.Enums;

namespace Rasid.Api.IntegrationTests;

[Collection(SqlServerCollection.Name)]
public sealed class AdminAuditLogsApiTests
{
    private const string Password = "Passw0rdX";
    private const string Url = "/api/admin/audit-logs";

    private readonly SqlServerFixture _fixture;

    public AdminAuditLogsApiTests(SqlServerFixture fixture)
    {
        _fixture = fixture;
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
        var token = (await login.Content.ReadFromJsonAsync<JsonElement>()).GetProperty("accessToken").GetString();
        client.DefaultRequestHeaders.Authorization = new AuthenticationHeaderValue("Bearer", token);

        return client;
    }

    private static async Task AddLogAsync(AuthApiFactory factory, string action, string target, DateTime createdAt)
    {
        using var scope = factory.Services.CreateScope();
        var db = scope.ServiceProvider.GetRequiredService<IAppDbContext>();
        db.AuditLogs.Add(AuditLog.Create(Guid.NewGuid(), action, "User", target, createdAt));
        await db.SaveChangesAsync();
    }

    private static DateTime Utc(int day, int hour, int minute = 0, int second = 0) =>
        new(2026, 12, day, hour, minute, second, DateTimeKind.Utc);

    private static async Task<string?[]> TargetsAsync(HttpClient client, string query)
    {
        var response = await client.GetAsync(Url + query);
        response.StatusCode.Should().Be(HttpStatusCode.OK);
        var body = await response.Content.ReadFromJsonAsync<JsonElement>();

        return body.GetProperty("items").EnumerateArray()
            .Select(x => x.GetProperty("targetId").GetString())
            .ToArray();
    }

    [Fact]
    public async Task Dates_are_whole_utc_days_and_the_newest_comes_first()
    {
        await using var factory = await FactoryAsync();
        var admin = await ClientAsync(factory, UserRole.Admin);
        await AddLogAsync(factory, AuditActions.RoleChange, "before", Utc(9, 23, 59, 59));
        await AddLogAsync(factory, AuditActions.RoleChange, "first", Utc(10, 0));
        await AddLogAsync(factory, AuditActions.AlertCreate, "last", Utc(11, 23, 59, 59));
        await AddLogAsync(factory, AuditActions.RoleChange, "after", Utc(12, 0));

        (await TargetsAsync(admin, "?from=2026-12-10&to=2026-12-11")).Should().Equal("last", "first");
        (await TargetsAsync(admin, "?from=2026-12-11")).Should().Equal("after", "last");
        (await TargetsAsync(admin, "?to=2026-12-10")).Should().Equal("first", "before");
        (await TargetsAsync(admin, "?to=9999-12-31")).Should().HaveCount(4);
        (await TargetsAsync(admin, $"?action={AuditActions.AlertCreate}")).Should().Equal("last");
        (await TargetsAsync(admin, "?page=2&pageSize=3")).Should().Equal("before");
    }

    [Fact]
    public async Task An_item_has_only_the_agreed_fields()
    {
        await using var factory = await FactoryAsync();
        var admin = await ClientAsync(factory, UserRole.Admin);
        await AddLogAsync(factory, AuditActions.RoleChange, "target", Utc(10, 0));

        var body = await admin.GetFromJsonAsync<JsonElement>(Url);

        body.GetProperty("total").GetInt32().Should().Be(1);
        body.GetProperty("items")[0].EnumerateObject().Select(x => x.Name).Should()
            .BeEquivalentTo("id", "actorId", "action", "targetType", "targetId", "createdAt");
    }

    [Theory]
    [InlineData("?action=unknown")]
    [InlineData("?action=ROLE.CHANGE")]
    [InlineData("?from=2026-12-11&to=2026-12-10")]
    [InlineData("?from=not-a-date")]
    [InlineData("?pageSize=51")]
    public async Task Invalid_query_values_are_400(string query)
    {
        await using var factory = await FactoryAsync();
        var admin = await ClientAsync(factory, UserRole.Admin);

        (await admin.GetAsync(Url + query)).StatusCode.Should().Be(HttpStatusCode.BadRequest);
    }

    [Theory]
    [InlineData(UserRole.User)]
    [InlineData(UserRole.Reviewer)]
    public async Task Only_admins_read_the_audit_log(UserRole role)
    {
        await using var factory = await FactoryAsync();
        var client = await ClientAsync(factory, role);

        (await factory.CreateClient().GetAsync(Url)).StatusCode.Should().Be(HttpStatusCode.Unauthorized);
        (await client.GetAsync(Url)).StatusCode.Should().Be(HttpStatusCode.Forbidden);
    }
}
