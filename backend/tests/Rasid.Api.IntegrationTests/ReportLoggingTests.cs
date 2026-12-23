using System.Net;
using System.Net.Http.Headers;
using System.Net.Http.Json;
using Microsoft.AspNetCore.TestHost;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Logging;
using Rasid.Api.IntegrationTests.Fixtures;
using Rasid.Api.IntegrationTests.TestSupport;
using Rasid.Api.Logging;
using Rasid.Application.DTOs.Auth;
using Serilog;
using Serilog.Events;
using Serilog.Extensions.Logging;

namespace Rasid.Api.IntegrationTests;

/// <summary>Report text must never reach the logs, on success or on rejection (BD-84).</summary>
[Collection(SqlServerCollection.Name)]
public sealed class ReportLoggingTests
{
    private const string Marker = "SECRET-REPORT-TEXT";
    private const string Phone = "01012345678";

    private readonly SqlServerFixture _fixture;

    public ReportLoggingTests(SqlServerFixture fixture)
    {
        _fixture = fixture;
    }

    [Fact]
    public async Task Report_requests_log_no_report_text()
    {
        var sink = new InMemoryLogSink();
        var logger = new LoggerConfiguration()
            .MinimumLevel.Information()
            .MinimumLevel.Override("Microsoft", LogEventLevel.Warning)
            .WriteTo.Sink(new AllowlistLogEventSink(sink))
            .CreateLogger();

        await using var baseFactory = new AuthApiFactory(
            await _fixture.CreateMigratedDatabaseAsync(),
            settings: new Dictionary<string, string?> { ["RASID_PII_PATTERNS_PATH"] = PiiTestPaths.PatternsPath });

        await using var factory = baseFactory.WithWebHostBuilder(builder => builder.ConfigureTestServices(services =>
            services.AddSingleton<ILoggerFactory>(new SerilogLoggerFactory(logger, dispose: true))));

        var client = factory.CreateClient();
        var register = await client.PostAsJsonAsync(
            "/api/auth/register",
            new RegisterRequest($"{Guid.NewGuid():N}@example.com", "Passw0rdX", "Ali"));
        var auth = (await register.Content.ReadFromJsonAsync<AuthResponse>())!;
        client.DefaultRequestHeaders.Authorization = new AuthenticationHeaderValue("Bearer", auth.AccessToken);

        var text = $"{Marker} call {Phone}";
        var accepted = await client.PostAsJsonAsync("/api/reports", new { text, consentGiven = true });
        var rejected = await client.PostAsJsonAsync("/api/reports", new { text, consentGiven = false });

        accepted.StatusCode.Should().Be(HttpStatusCode.Created);
        rejected.StatusCode.Should().Be(HttpStatusCode.BadRequest);

        // Proves the sink really captured these requests, so the check below is not empty.
        sink.Events
            .Where(e => e.Properties.TryGetValue("Route", out var route) && route.ToString().Contains("api/reports"))
            .Should().HaveCount(2);

        foreach (var logEvent in sink.Events)
        {
            var line = logEvent.RenderMessage()
                       + " " + string.Join(" ", logEvent.Properties.Values.Select(v => v.ToString()))
                       + " " + logEvent.Exception;

            line.Should().NotContain(Marker).And.NotContain(Phone);
        }
    }
}
