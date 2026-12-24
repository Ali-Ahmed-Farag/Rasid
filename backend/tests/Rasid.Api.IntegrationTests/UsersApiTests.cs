using System.Net;
using System.Net.Http.Headers;
using System.Net.Http.Json;
using System.Text.Json;
using Microsoft.Extensions.DependencyInjection;
using Rasid.Api.IntegrationTests.Fixtures;
using Rasid.Api.IntegrationTests.TestSupport;
using Rasid.Application.DTOs.Auth;
using Rasid.Application.Interfaces;
using Rasid.Domain.Entities;
using Rasid.Domain.Enums;

namespace Rasid.Api.IntegrationTests;

[Collection(SqlServerCollection.Name)]
public sealed class UsersApiTests
{
    private const string Password = "Passw0rdX";
    private const string Url = "/api/users/me/data";

    private readonly SqlServerFixture _fixture;

    public UsersApiTests(SqlServerFixture fixture)
    {
        _fixture = fixture;
    }

    private async Task<AuthApiFactory> FactoryAsync() => new(
        await _fixture.CreateMigratedDatabaseAsync(),
        settings: new Dictionary<string, string?> { ["RASID_PII_PATTERNS_PATH"] = PiiTestPaths.PatternsPath });

    private static Task<HttpResponseMessage> DeleteAsync(HttpClient client, bool confirmation) =>
        client.SendAsync(new HttpRequestMessage(HttpMethod.Delete, Url)
        {
            Content = JsonContent.Create(new { confirmation }),
        });

    [Fact]
    public async Task A_user_deletes_the_account_and_the_old_tokens_stop_working()
    {
        await using var factory = await FactoryAsync();
        var client = factory.CreateClient();
        var email = $"{Guid.NewGuid():N}@example.com";
        var register = await client.PostAsJsonAsync("/api/auth/register", new RegisterRequest(email, Password, "Ali"));
        var auth = (await register.Content.ReadFromJsonAsync<AuthResponse>())!;
        client.DefaultRequestHeaders.Authorization = new AuthenticationHeaderValue("Bearer", auth.AccessToken);
        await client.PostAsJsonAsync("/api/reports", new { text = "a long enough text", consentGiven = true });

        (await DeleteAsync(client, confirmation: false)).StatusCode.Should().Be(HttpStatusCode.BadRequest);

        var response = await DeleteAsync(client, confirmation: true);

        response.StatusCode.Should().Be(HttpStatusCode.OK);
        var body = await response.Content.ReadFromJsonAsync<JsonElement>();
        body.GetProperty("deleted").GetBoolean().Should().BeTrue();
        var counts = body.GetProperty("deletedCounts");
        counts.GetProperty("scans").GetInt32().Should().Be(0);
        counts.GetProperty("reports").GetInt32().Should().Be(1);
        counts.GetProperty("devices").GetInt32().Should().Be(0);
        counts.GetProperty("sessions").GetInt32().Should().Be(1);

        (await client.GetAsync("/api/auth/me")).StatusCode.Should().Be(HttpStatusCode.Unauthorized);
        (await client.PostAsJsonAsync("/api/auth/refresh", new RefreshRequest(auth.RefreshToken)))
            .StatusCode.Should().Be(HttpStatusCode.Unauthorized);
        (await client.PostAsJsonAsync("/api/auth/login", new LoginRequest(email, Password)))
            .StatusCode.Should().Be(HttpStatusCode.Unauthorized);
    }

    [Theory]
    [InlineData(UserRole.Reviewer)]
    [InlineData(UserRole.Admin)]
    public async Task Only_the_user_role_can_delete_its_data(UserRole role)
    {
        await using var factory = await FactoryAsync();
        var client = factory.CreateClient();
        var email = $"{Guid.NewGuid():N}@example.com";

        (await DeleteAsync(client, confirmation: true)).StatusCode.Should().Be(HttpStatusCode.Unauthorized);

        using (var scope = factory.Services.CreateScope())
        {
            var db = scope.ServiceProvider.GetRequiredService<IAppDbContext>();
            var passwords = scope.ServiceProvider.GetRequiredService<IPasswordService>();
            db.Users.Add(User.CreateWithRole(email, "Test", passwords.Hash(Password), role, DateTime.UtcNow));
            await db.SaveChangesAsync();
        }

        var login = await client.PostAsJsonAsync("/api/auth/login", new LoginRequest(email, Password));
        var auth = (await login.Content.ReadFromJsonAsync<AuthResponse>())!;
        client.DefaultRequestHeaders.Authorization = new AuthenticationHeaderValue("Bearer", auth.AccessToken);

        (await DeleteAsync(client, confirmation: true)).StatusCode.Should().Be(HttpStatusCode.Forbidden);
    }
}
