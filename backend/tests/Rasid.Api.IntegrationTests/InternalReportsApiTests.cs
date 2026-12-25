using System.Net;
using System.Net.Http.Headers;
using System.Net.Http.Json;
using System.Text.Json;
using Microsoft.AspNetCore.TestHost;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Logging;
using Rasid.Api.IntegrationTests.Fixtures;
using Rasid.Api.IntegrationTests.TestSupport;
using Rasid.Api.Logging;
using Rasid.Application.Common;
using Rasid.Application.DTOs.Auth;
using Rasid.Application.Interfaces;
using Rasid.Domain.Entities;
using Rasid.Domain.Enums;
using Serilog;
using Serilog.Events;
using Serilog.Extensions.Logging;

namespace Rasid.Api.IntegrationTests;

[Collection(SqlServerCollection.Name)]
public sealed class InternalReportsApiTests
{
    private const string Url = "/internal/reports/accepted";

    // Built at run time so no secret-looking literal is committed.
    private static readonly string ServiceKey = new('i', 32);
    private static readonly string AiKey = new('a', 32);

    private readonly SqlServerFixture _fixture;

    public InternalReportsApiTests(SqlServerFixture fixture)
    {
        _fixture = fixture;
    }

    private async Task<AuthApiFactory> FactoryAsync(string? internalKey = null) => new(
        await _fixture.CreateMigratedDatabaseAsync(),
        settings: new Dictionary<string, string?>
        {
            ["RASID_INTERNAL_SERVICE_KEY"] = internalKey ?? ServiceKey,
            ["RASID_AI_SERVICE_KEY"] = AiKey,
        });

    private static HttpClient Client(AuthApiFactory factory, string? key)
    {
        var client = factory.CreateClient();

        if (key is not null)
        {
            client.DefaultRequestHeaders.Add("X-Service-Key", key);
        }

        return client;
    }

    private static async Task<Guid> AddAcceptedAsync(AuthApiFactory factory, DateTime reviewedAt)
    {
        using var scope = factory.Services.CreateScope();
        var db = scope.ServiceProvider.GetRequiredService<IAppDbContext>();
        var user = User.Create($"{Guid.NewGuid():N}@example.com", "Ali", "hash", reviewedAt);
        var report = Report.Create(user.Id, null, "some report text", Category.Scam, null, true, reviewedAt);

        db.Users.Add(user);
        db.Reports.Add(report);
        db.ReviewDecisions.Add(report.Accept(Guid.NewGuid(), null, null, reviewedAt));
        await db.SaveChangesAsync();

        return report.Id;
    }

    [Fact]
    public async Task Accepted_returns_only_the_three_fields_and_the_remaining_count()
    {
        await using var factory = await FactoryAsync();
        var older = await AddAcceptedAsync(factory, DateTime.UtcNow.AddHours(-2));
        await AddAcceptedAsync(factory, DateTime.UtcNow.AddHours(-1));
        var client = Client(factory, ServiceKey);

        var response = await client.GetAsync($"{Url}?limit=1");

        response.StatusCode.Should().Be(HttpStatusCode.OK);
        response.Headers.GetValues("X-Pending-Count").Should().Equal("1");
        var items = await response.Content.ReadFromJsonAsync<JsonElement>();
        items.GetArrayLength().Should().Be(1);
        items[0].GetProperty("reportId").GetGuid().Should().Be(older);
        items[0].GetProperty("category").GetString().Should().Be("Scam");
        items[0].EnumerateObject().Select(p => p.Name)
            .Should().BeEquivalentTo("reportId", "cleanedText", "category");

        (await client.GetAsync($"{Url}?limit=501")).StatusCode.Should().Be(HttpStatusCode.BadRequest);
    }

    [Fact]
    public async Task The_outcome_endpoint_follows_the_outcome_table()
    {
        await using var factory = await FactoryAsync();
        var id = await AddAcceptedAsync(factory, DateTime.UtcNow);
        var client = Client(factory, ServiceKey);

        async Task<HttpStatusCode> SendAsync(Guid reportId, string outcome, string? datasetVersion) =>
            (await client.PostAsJsonAsync(
                $"/internal/reports/{reportId}/outcome",
                new { outcome, datasetVersion })).StatusCode;

        (await SendAsync(id, "Ingested", null)).Should().Be(HttpStatusCode.BadRequest);
        (await SendAsync(id, "Ingested", "bad version")).Should().Be(HttpStatusCode.BadRequest);
        (await SendAsync(id, "Ingested", "ds-1")).Should().Be(HttpStatusCode.NoContent);
        (await SendAsync(id, "Ingested", "ds-1")).Should().Be(HttpStatusCode.NoContent);
        (await SendAsync(id, "Ingested", "ds-2")).Should().Be(HttpStatusCode.Conflict);
        (await SendAsync(Guid.NewGuid(), "Ingested", "ds-1")).Should().Be(HttpStatusCode.NotFound);
        (await SendAsync(Guid.NewGuid(), "Discarded", null)).Should().Be(HttpStatusCode.NoContent);
    }

    [Fact]
    public async Task A_bad_or_missing_key_is_401_with_one_audit_row_per_minute()
    {
        await using var factory = await FactoryAsync();

        foreach (var key in new[] { null, "wrong", AiKey })
        {
            (await Client(factory, key).GetAsync(Url)).StatusCode.Should().Be(HttpStatusCode.Unauthorized);
        }

        using var scope = factory.Services.CreateScope();
        var audit = await scope.ServiceProvider.GetRequiredService<IAppDbContext>().AuditLogs.SingleAsync();
        audit.Action.Should().Be(AuditActions.ServiceKeyFailed);
        audit.ActorId.Should().Be(Guid.Empty);
        audit.TargetType.Should().Be("internal");
        audit.TargetId.Should().BeNull();
    }

    [Fact]
    public async Task A_user_token_does_not_open_the_internal_routes()
    {
        await using var factory = await FactoryAsync();
        var client = factory.CreateClient();
        var register = await client.PostAsJsonAsync(
            "/api/auth/register",
            new RegisterRequest($"{Guid.NewGuid():N}@example.com", "Passw0rdX", "Ali"));
        var auth = (await register.Content.ReadFromJsonAsync<AuthResponse>())!;
        client.DefaultRequestHeaders.Authorization = new AuthenticationHeaderValue("Bearer", auth.AccessToken);

        (await client.GetAsync(Url)).StatusCode.Should().Be(HttpStatusCode.Unauthorized);
    }

    [Theory]
    [InlineData("")]
    [InlineData("same-as-ai")]
    public async Task It_fails_closed_when_the_key_is_missing_or_equals_the_ai_key(string configured)
    {
        var key = configured.Length == 0 ? string.Empty : AiKey;
        await using var factory = await FactoryAsync(key);

        var response = await Client(factory, AiKey).GetAsync(Url);

        response.StatusCode.Should().Be(HttpStatusCode.Unauthorized);
    }

    [Fact]
    public async Task The_service_key_is_never_logged()
    {
        var sink = new InMemoryLogSink();
        var logger = new LoggerConfiguration()
            .MinimumLevel.Information()
            .MinimumLevel.Override("Microsoft", LogEventLevel.Warning)
            .WriteTo.Sink(new AllowlistLogEventSink(sink))
            .CreateLogger();

        await using var baseFactory = await FactoryAsync();
        await using var factory = baseFactory.WithWebHostBuilder(builder => builder.ConfigureTestServices(services =>
            services.AddSingleton<ILoggerFactory>(new SerilogLoggerFactory(logger, dispose: true))));

        var client = factory.CreateClient();
        client.DefaultRequestHeaders.Add("X-Service-Key", ServiceKey);
        (await client.GetAsync(Url)).StatusCode.Should().Be(HttpStatusCode.OK);

        sink.Events.Should().NotBeEmpty();

        foreach (var logEvent in sink.Events)
        {
            var line = logEvent.RenderMessage()
                       + " " + string.Join(" ", logEvent.Properties.Values.Select(v => v.ToString()))
                       + " " + logEvent.Exception;

            line.Should().NotContain(ServiceKey);
        }
    }

    [Fact]
    public async Task Internal_routes_are_documented_in_the_internal_swagger_only()
    {
        await using var factory = await FactoryAsync();
        var client = factory.CreateClient();

        var publicDoc = await client.GetFromJsonAsync<JsonElement>("/swagger/v1/swagger.json");
        var internalDoc = await client.GetFromJsonAsync<JsonElement>("/swagger/internal/swagger.json");

        publicDoc.GetProperty("paths").TryGetProperty(Url, out _).Should().BeFalse();
        publicDoc.GetProperty("components").GetProperty("securitySchemes")
            .TryGetProperty("ServiceKey", out _).Should().BeFalse();

        internalDoc.GetProperty("paths").GetProperty(Url).GetProperty("get").GetProperty("security")[0]
            .TryGetProperty("ServiceKey", out _).Should().BeTrue();
        internalDoc.GetProperty("components").GetProperty("securitySchemes").GetProperty("ServiceKey")
            .GetProperty("name").GetString().Should().Be("X-Service-Key");
    }
}
