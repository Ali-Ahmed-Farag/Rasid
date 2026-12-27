using System.Net;
using System.Net.Http.Headers;
using System.Net.Http.Json;
using System.Text.Json;
using Microsoft.EntityFrameworkCore;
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
public sealed class AdminUsersApiTests
{
    private const string Password = "Passw0rdX";
    private const string Url = "/api/admin/users";

    private readonly SqlServerFixture _fixture;

    public AdminUsersApiTests(SqlServerFixture fixture)
    {
        _fixture = fixture;
    }

    private async Task<AuthApiFactory> FactoryAsync() => new(await _fixture.CreateMigratedDatabaseAsync());

    private static async Task<(HttpClient Client, Guid Id)> ClientAsync(AuthApiFactory factory, UserRole role)
    {
        var email = $"{Guid.NewGuid():N}@example.com";
        Guid id;

        using (var scope = factory.Services.CreateScope())
        {
            var db = scope.ServiceProvider.GetRequiredService<IAppDbContext>();
            var passwords = scope.ServiceProvider.GetRequiredService<IPasswordService>();
            var user = User.CreateWithRole(email, "Test", passwords.Hash(Password), role, DateTime.UtcNow);
            db.Users.Add(user);
            await db.SaveChangesAsync();
            id = user.Id;
        }

        var client = factory.CreateClient();
        var login = await client.PostAsJsonAsync("/api/auth/login", new LoginRequest(email, Password));
        var token = (await JsonAsync(login)).GetProperty("accessToken").GetString();
        client.DefaultRequestHeaders.Authorization = new AuthenticationHeaderValue("Bearer", token);

        return (client, id);
    }

    private static async Task<JsonElement> JsonAsync(HttpResponseMessage response) =>
        await response.Content.ReadFromJsonAsync<JsonElement>();

    private static async Task<int> RoleAuditCountAsync(AuthApiFactory factory)
    {
        using var scope = factory.Services.CreateScope();
        var db = scope.ServiceProvider.GetRequiredService<IAppDbContext>();

        return await db.AuditLogs.CountAsync(x => x.Action == AuditActions.RoleChange);
    }

    private static Task<HttpResponseMessage> ChangeAsync(HttpClient client, Guid id, object? role) =>
        client.PutAsJsonAsync($"{Url}/{id}/role", new { role });

    [Fact]
    public async Task An_admin_lists_users_and_filters_by_role()
    {
        await using var factory = await FactoryAsync();
        var (admin, _) = await ClientAsync(factory, UserRole.Admin);
        var (_, reviewerId) = await ClientAsync(factory, UserRole.Reviewer);

        var response = await admin.GetAsync($"{Url}?role=Reviewer");

        response.StatusCode.Should().Be(HttpStatusCode.OK);
        var item = (await JsonAsync(response)).GetProperty("items").EnumerateArray().Should()
            .ContainSingle(x => x.GetProperty("id").GetGuid() == reviewerId).Which;
        item.EnumerateObject().Select(x => x.Name).Should()
            .BeEquivalentTo("id", "email", "role", "status", "createdAt");
    }

    [Theory]
    [InlineData("?role=99")]
    [InlineData("?role=Unknown")]
    [InlineData("?pageSize=51")]
    public async Task Invalid_query_values_are_400(string query)
    {
        await using var factory = await FactoryAsync();
        var (admin, _) = await ClientAsync(factory, UserRole.Admin);

        (await admin.GetAsync(Url + query)).StatusCode.Should().Be(HttpStatusCode.BadRequest);
    }

    [Theory]
    [InlineData(UserRole.User)]
    [InlineData(UserRole.Reviewer)]
    public async Task Only_admins_reach_the_user_endpoints(UserRole role)
    {
        await using var factory = await FactoryAsync();
        var (client, _) = await ClientAsync(factory, role);

        (await factory.CreateClient().GetAsync(Url)).StatusCode.Should().Be(HttpStatusCode.Unauthorized);
        (await client.GetAsync(Url)).StatusCode.Should().Be(HttpStatusCode.Forbidden);
        (await ChangeAsync(client, Guid.NewGuid(), "Admin")).StatusCode.Should().Be(HttpStatusCode.Forbidden);
    }

    [Fact]
    public async Task A_role_change_applies_at_once_and_is_audited_once()
    {
        await using var factory = await FactoryAsync();
        var (admin, _) = await ClientAsync(factory, UserRole.Admin);
        var (user, userId) = await ClientAsync(factory, UserRole.User);

        var changed = await ChangeAsync(admin, userId, "Reviewer");

        changed.StatusCode.Should().Be(HttpStatusCode.OK);
        (await JsonAsync(changed)).GetProperty("role").GetString().Should().Be("Reviewer");
        // The old access token gets the new role at once (BD-73).
        (await user.GetAsync("/api/admin/reports")).StatusCode.Should().Be(HttpStatusCode.OK);
        (await ChangeAsync(admin, userId, "Reviewer")).StatusCode.Should().Be(HttpStatusCode.OK);
        (await RoleAuditCountAsync(factory)).Should().Be(1);
    }

    [Fact]
    public async Task Changing_your_own_role_is_409()
    {
        await using var factory = await FactoryAsync();
        var (admin, adminId) = await ClientAsync(factory, UserRole.Admin);

        (await ChangeAsync(admin, adminId, "User")).StatusCode.Should().Be(HttpStatusCode.Conflict);
        (await RoleAuditCountAsync(factory)).Should().Be(0);
    }

    [Fact]
    public async Task An_unknown_user_is_404_and_a_bad_role_is_400()
    {
        await using var factory = await FactoryAsync();
        var (admin, _) = await ClientAsync(factory, UserRole.Admin);

        (await ChangeAsync(admin, Guid.NewGuid(), "User")).StatusCode.Should().Be(HttpStatusCode.NotFound);
        (await ChangeAsync(admin, Guid.NewGuid(), 99)).StatusCode.Should().Be(HttpStatusCode.BadRequest);
        (await ChangeAsync(admin, Guid.NewGuid(), null)).StatusCode.Should().Be(HttpStatusCode.BadRequest);
    }
}
