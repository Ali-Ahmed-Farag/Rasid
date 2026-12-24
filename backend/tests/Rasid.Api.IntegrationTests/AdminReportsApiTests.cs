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
public sealed class AdminReportsApiTests
{
    private const string Password = "Passw0rdX";

    private readonly SqlServerFixture _fixture;

    public AdminReportsApiTests(SqlServerFixture fixture)
    {
        _fixture = fixture;
    }

    private async Task<AuthApiFactory> FactoryAsync() => new(
        await _fixture.CreateMigratedDatabaseAsync(),
        settings: new Dictionary<string, string?> { ["RASID_PII_PATTERNS_PATH"] = PiiTestPaths.PatternsPath });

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

    private static async Task<Guid> ReportAsync(AuthApiFactory factory)
    {
        var user = await ClientAsync(factory, UserRole.User);
        var response = await user.PostAsJsonAsync(
            "/api/reports",
            new { text = "a long enough text", consentGiven = true });

        return (await JsonAsync(response)).GetProperty("id").GetGuid();
    }

    [Fact]
    public async Task A_reviewer_lists_opens_and_accepts_a_report()
    {
        await using var factory = await FactoryAsync();
        var id = await ReportAsync(factory);
        var reviewer = await ClientAsync(factory, UserRole.Reviewer);
        var url = $"/api/admin/reports/{id}";

        var list = await JsonAsync(await reviewer.GetAsync("/api/admin/reports"));
        list.GetProperty("items")[0].GetProperty("id").GetGuid().Should().Be(id);

        var missingCategory = await reviewer.PutAsJsonAsync($"{url}/review", new { decision = "Accept" });
        missingCategory.StatusCode.Should().Be(HttpStatusCode.BadRequest);
        (await JsonAsync(missingCategory)).GetProperty("details")[0].GetProperty("field").GetString()
            .Should().Be("category");

        var accepted = await reviewer.PutAsJsonAsync(
            $"{url}/review",
            new { decision = "Accept", category = "Scam", note = "checked" });
        accepted.StatusCode.Should().Be(HttpStatusCode.OK);

        var detail = await JsonAsync(await reviewer.GetAsync(url));
        detail.GetProperty("status").GetString().Should().Be("Accepted");
        detail.GetProperty("decision").GetString().Should().Be("Accept");
        detail.EnumerateObject().Select(p => p.Name).Should().NotContain(["scanId", "userId", "reviewedBy"]);

        var again = await reviewer.PutAsJsonAsync($"{url}/review", new { decision = "Reject" });
        again.StatusCode.Should().Be(HttpStatusCode.Conflict);
    }

    [Theory]
    [InlineData("Unknown")]
    [InlineData("99")]
    public async Task An_invalid_status_filter_is_400(string status)
    {
        await using var factory = await FactoryAsync();
        var reviewer = await ClientAsync(factory, UserRole.Reviewer);

        var response = await reviewer.GetAsync($"/api/admin/reports?status={status}");

        response.StatusCode.Should().Be(HttpStatusCode.BadRequest);
    }

    [Theory]
    [InlineData(UserRole.User)]
    [InlineData(UserRole.Admin)]
    public async Task Only_the_reviewer_role_can_reach_the_review_endpoints(UserRole role)
    {
        await using var factory = await FactoryAsync();
        var client = await ClientAsync(factory, role);
        var url = $"/api/admin/reports/{Guid.NewGuid()}";

        (await factory.CreateClient().GetAsync("/api/admin/reports")).StatusCode
            .Should().Be(HttpStatusCode.Unauthorized);
        (await client.GetAsync("/api/admin/reports")).StatusCode.Should().Be(HttpStatusCode.Forbidden);
        (await client.GetAsync(url)).StatusCode.Should().Be(HttpStatusCode.Forbidden);
        (await client.PutAsJsonAsync($"{url}/review", new { decision = "Reject" }))
            .StatusCode.Should().Be(HttpStatusCode.Forbidden);
    }
}
