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
public sealed class ReportsApiTests
{
    private const string Password = "Passw0rdX";
    private const string Phone = "01012345678";

    private readonly SqlServerFixture _fixture;

    public ReportsApiTests(SqlServerFixture fixture)
    {
        _fixture = fixture;
    }

    private async Task<AuthApiFactory> FactoryAsync(string patternsPath) => new(
        await _fixture.CreateMigratedDatabaseAsync(),
        settings: new Dictionary<string, string?> { ["RASID_PII_PATTERNS_PATH"] = patternsPath });

    private static async Task<HttpClient> UserClientAsync(AuthApiFactory factory)
    {
        var client = factory.CreateClient();
        var response = await client.PostAsJsonAsync(
            "/api/auth/register",
            new RegisterRequest($"{Guid.NewGuid():N}@example.com", Password, "Ali"));

        var auth = (await response.Content.ReadFromJsonAsync<AuthResponse>())!;
        client.DefaultRequestHeaders.Authorization = new AuthenticationHeaderValue("Bearer", auth.AccessToken);

        return client;
    }

    private static async Task<JsonElement> JsonAsync(HttpResponseMessage response) =>
        await response.Content.ReadFromJsonAsync<JsonElement>();

    [Fact]
    public async Task A_text_report_is_created_scrubbed_and_listed()
    {
        await using var factory = await FactoryAsync(PiiTestPaths.PatternsPath);
        var client = await UserClientAsync(factory);

        var response = await client.PostAsJsonAsync(
            "/api/reports",
            new { text = $"please call {Phone} now", consentGiven = true });

        response.StatusCode.Should().Be(HttpStatusCode.Created);
        var created = await JsonAsync(response);
        created.GetProperty("status").GetString().Should().Be("PendingReview");

        var mine = await JsonAsync(await client.GetAsync("/api/reports/mine"));
        mine.GetProperty("total").GetInt32().Should().Be(1);
        mine.GetProperty("items")[0].GetProperty("id").GetGuid().Should().Be(created.GetProperty("id").GetGuid());

        using var scope = factory.Services.CreateScope();
        var report = await scope.ServiceProvider.GetRequiredService<IAppDbContext>().Reports.SingleAsync();
        report.CleanedText.Should().Contain("[PHONE]").And.NotContain(Phone);
    }

    [Fact]
    public async Task Without_patterns_the_report_is_rejected_with_422_and_nothing_is_saved()
    {
        await using var factory = await FactoryAsync(string.Empty);
        var client = await UserClientAsync(factory);

        var response = await client.PostAsJsonAsync(
            "/api/reports",
            new { text = "a long enough text", consentGiven = true });

        response.StatusCode.Should().Be(HttpStatusCode.UnprocessableEntity);
        (await JsonAsync(response)).GetProperty("code").GetString().Should().Be(ErrorCodes.PiiScrubFailed);

        using var scope = factory.Services.CreateScope();
        (await scope.ServiceProvider.GetRequiredService<IAppDbContext>().Reports.AnyAsync()).Should().BeFalse();
    }

    [Fact]
    public async Task Invalid_requests_are_400_with_localized_details()
    {
        await using var factory = await FactoryAsync(PiiTestPaths.PatternsPath);
        var client = await UserClientAsync(factory);
        var body = new { scanId = Guid.NewGuid(), text = "a long enough text", consentGiven = false };

        client.DefaultRequestHeaders.AcceptLanguage.ParseAdd("en");
        var english = await client.PostAsJsonAsync("/api/reports", body);

        client.DefaultRequestHeaders.AcceptLanguage.Clear();
        client.DefaultRequestHeaders.AcceptLanguage.ParseAdd("ar");
        var arabic = await client.PostAsJsonAsync("/api/reports", body);

        english.StatusCode.Should().Be(HttpStatusCode.BadRequest);
        var en = await JsonAsync(english);
        var ar = await JsonAsync(arabic);

        en.GetProperty("details").EnumerateArray().Select(d => d.GetProperty("field").GetString()!)
            .Should().BeEquivalentTo("consentGiven", "text");
        en.GetProperty("message").GetString().Should().NotBe(ar.GetProperty("message").GetString());
    }

    [Theory]
    [InlineData(UserRole.Reviewer)]
    [InlineData(UserRole.Admin)]
    public async Task Only_the_user_role_can_reach_the_report_endpoints(UserRole role)
    {
        await using var factory = await FactoryAsync(PiiTestPaths.PatternsPath);
        var client = factory.CreateClient();
        var email = $"{Guid.NewGuid():N}@example.com";

        (await client.GetAsync("/api/reports/mine")).StatusCode.Should().Be(HttpStatusCode.Unauthorized);

        using (var scope = factory.Services.CreateScope())
        {
            var db = scope.ServiceProvider.GetRequiredService<IAppDbContext>();
            var passwords = scope.ServiceProvider.GetRequiredService<IPasswordService>();
            db.Users.Add(User.CreateWithRole(email, "Test", passwords.Hash(Password), role, DateTime.UtcNow));
            await db.SaveChangesAsync();
        }

        var login = await client.PostAsJsonAsync("/api/auth/login", new LoginRequest(email, Password));
        var token = (await JsonAsync(login)).GetProperty("accessToken").GetString();
        client.DefaultRequestHeaders.Authorization = new AuthenticationHeaderValue("Bearer", token);

        (await client.GetAsync("/api/reports/mine")).StatusCode.Should().Be(HttpStatusCode.Forbidden);
        (await client.PostAsJsonAsync("/api/reports", new { text = "a long enough text", consentGiven = true }))
            .StatusCode.Should().Be(HttpStatusCode.Forbidden);
    }
}
