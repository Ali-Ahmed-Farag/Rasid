using System.Net;
using System.Net.Http.Headers;
using System.Net.Http.Json;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;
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
public sealed class ModelQualityApiTests
{
    private const string Password = "Passw0rdX";
    private const string PublishUrl = "/api/admin/model-quality";
    private const string ReadUrl = "/api/admin/stats/model-quality";

    private readonly SqlServerFixture _fixture;

    public ModelQualityApiTests(SqlServerFixture fixture)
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
        var token = (await JsonAsync(login)).GetProperty("accessToken").GetString();
        client.DefaultRequestHeaders.Authorization = new AuthenticationHeaderValue("Bearer", token);

        return client;
    }

    private static async Task<JsonElement> JsonAsync(HttpResponseMessage response) =>
        await response.Content.ReadFromJsonAsync<JsonElement>();

    private static string Report(string testSet, string testSetVersion, string evaluatedAt)
    {
        var directory = new DirectoryInfo(AppContext.BaseDirectory);

        while (directory is not null && !Directory.Exists(Path.Combine(directory.FullName, "ai", "contracts")))
        {
            directory = directory.Parent;
        }

        var path = Path.Combine(
            directory!.FullName, "ai", "contracts", "examples", $"model-quality-{testSet}.example.json");
        var report = JsonNode.Parse(File.ReadAllText(path))!;
        report["testSetVersion"] = testSetVersion;
        report["evaluatedAt"] = evaluatedAt;

        return report.ToJsonString();
    }

    private static Task<HttpResponseMessage> PublishAsync(HttpClient client, string json) =>
        client.PostAsync(PublishUrl, new StringContent(json, Encoding.UTF8, "application/json"));

    private static async Task<string?> VersionAsync(HttpClient client, string query = "")
    {
        var response = await client.GetAsync(ReadUrl + query);
        response.StatusCode.Should().Be(HttpStatusCode.OK);

        return (await JsonAsync(response)).GetProperty("testSetVersion").GetString();
    }

    [Fact]
    public async Task Egy_comes_first_then_open_and_the_latest_evaluation_wins()
    {
        await using var factory = await FactoryAsync();
        var admin = await ClientAsync(factory, UserRole.Admin);

        var none = await admin.GetAsync(ReadUrl);
        none.StatusCode.Should().Be(HttpStatusCode.NotFound);
        (await JsonAsync(none)).GetProperty("code").GetString().Should().Be("model_quality_unavailable");

        (await PublishAsync(admin, Report("open", "open-new", "2026-12-20T00:00:00Z")))
            .StatusCode.Should().Be(HttpStatusCode.Created);
        await PublishAsync(admin, Report("open", "open-old", "2026-12-01T00:00:00Z"));

        (await VersionAsync(admin)).Should().Be("open-new");
        (await admin.GetAsync($"{ReadUrl}?testSet=egy")).StatusCode.Should().Be(HttpStatusCode.NotFound);

        await PublishAsync(admin, Report("egy", "egy-1", "2026-12-10T00:00:00Z"));

        (await VersionAsync(admin)).Should().Be("egy-1");
        (await VersionAsync(admin, "?testSet=open")).Should().Be("open-new");
        (await admin.GetAsync($"{ReadUrl}?testSet=Egy")).StatusCode.Should().Be(HttpStatusCode.BadRequest);
    }

    [Fact]
    public async Task A_report_is_stored_as_sent_audited_and_published_once()
    {
        await using var factory = await FactoryAsync();
        var admin = await ClientAsync(factory, UserRole.Admin);
        var report = Report("egy", "egy-1", "2026-12-10T00:00:00Z");

        (await PublishAsync(admin, report)).StatusCode.Should().Be(HttpStatusCode.Created);
        (await PublishAsync(admin, report)).StatusCode.Should().Be(HttpStatusCode.Conflict);

        using var scope = factory.Services.CreateScope();
        var db = scope.ServiceProvider.GetRequiredService<IAppDbContext>();
        (await db.ModelQualityReports.Select(x => x.ReportJson).SingleAsync()).Should().Be(report);
        (await db.AuditLogs.CountAsync(x => x.Action == AuditActions.QualityPublish)).Should().Be(1);
    }

    [Theory]
    [InlineData("{}")]
    [InlineData("null")]
    [InlineData("not json")]
    public async Task A_report_against_the_schema_is_400(string json)
    {
        await using var factory = await FactoryAsync();
        var admin = await ClientAsync(factory, UserRole.Admin);

        (await PublishAsync(admin, json)).StatusCode.Should().Be(HttpStatusCode.BadRequest);
    }

    [Theory]
    [InlineData(UserRole.User)]
    [InlineData(UserRole.Reviewer)]
    public async Task Only_admins_publish_and_read(UserRole role)
    {
        await using var factory = await FactoryAsync();
        var client = await ClientAsync(factory, role);

        (await factory.CreateClient().GetAsync(ReadUrl)).StatusCode.Should().Be(HttpStatusCode.Unauthorized);
        (await client.GetAsync(ReadUrl)).StatusCode.Should().Be(HttpStatusCode.Forbidden);
        (await PublishAsync(client, "{}")).StatusCode.Should().Be(HttpStatusCode.Forbidden);
    }
}
