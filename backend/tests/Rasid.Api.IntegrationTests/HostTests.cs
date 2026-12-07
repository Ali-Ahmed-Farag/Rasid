using System.Net;
using System.Text.Json;
using Rasid.Api.IntegrationTests.TestSupport;
using Rasid.Api.Logging;
using Serilog.Events;
using Serilog.Parsing;

namespace Rasid.Api.IntegrationTests;

public class HostTests : IClassFixture<RasidFactory>
{
    private readonly RasidFactory _factory;

    public HostTests(RasidFactory factory)
    {
        _factory = factory;
    }

    [Fact]
    public async Task Health_live_returns_200()
    {
        var client = _factory.CreateClient();

        var response = await client.GetAsync("/health/live");

        response.StatusCode.Should().Be(HttpStatusCode.OK);
    }

    [Fact]
    public async Task Unknown_route_returns_404()
    {
        var client = _factory.CreateClient();

        var response = await client.GetAsync("/no/such/route");

        response.StatusCode.Should().Be(HttpStatusCode.NotFound);
    }

    [Fact]
    public async Task Security_headers_are_present()
    {
        var client = _factory.CreateClient();

        var response = await client.GetAsync("/api/ping");

        response.StatusCode.Should().Be(HttpStatusCode.OK);
        response.Headers.GetValues("X-Content-Type-Options").Should().ContainSingle().Which.Should().Be("nosniff");
        response.Headers.GetValues("Referrer-Policy").Should().ContainSingle().Which.Should().Be("no-referrer");
        (response.Headers.CacheControl?.NoStore ?? false).Should().BeFalse();
    }

    [Fact]
    public async Task Scan_responses_are_not_cacheable()
    {
        var client = _factory.CreateClient();

        var response = await client.GetAsync("/api/scans/abc");

        response.Headers.CacheControl.Should().NotBeNull();
        response.Headers.CacheControl!.NoStore.Should().BeTrue();
    }

    [Fact]
    public async Task Auth_responses_are_not_cacheable_because_they_carry_tokens()
    {
        var client = _factory.CreateClient();

        var response = await client.GetAsync("/api/auth/me");

        response.Headers.CacheControl.Should().NotBeNull();
        response.Headers.CacheControl!.NoStore.Should().BeTrue();
    }

    [Fact]
    public async Task Swagger_v1_has_no_internal_paths()
    {
        var paths = await SwaggerPathsAsync("v1");

        paths.Should().Contain("/api/ping");
        paths.Where(p => p.StartsWith("/internal", StringComparison.Ordinal)).Should().BeEmpty();
    }

    [Fact]
    public async Task Swagger_internal_document_has_only_internal_paths()
    {
        var paths = await SwaggerPathsAsync("internal");

        paths.Should().Contain("/internal/ping");
        paths.Where(p => !p.StartsWith("/internal", StringComparison.Ordinal)).Should().BeEmpty();
    }

    [Fact]
    public void Allowlist_sink_drops_properties_outside_the_allowlist()
    {
        var inner = new InMemoryLogSink();
        var sink = new AllowlistLogEventSink(inner);
        var template = new MessageTemplateParser().Parse("{Content} {Route}");
        var logEvent = new LogEvent(
            DateTimeOffset.UtcNow,
            LogEventLevel.Information,
            null,
            template,
            new[]
            {
                new LogEventProperty("Content", new ScalarValue("SECRET")),
                new LogEventProperty("Route", new ScalarValue("api/ping")),
            });

        sink.Emit(logEvent);

        var emitted = inner.Events.Single();
        emitted.Properties.Keys.Should().BeEquivalentTo(new[] { "Route" });
        emitted.RenderMessage().Should().NotContain("SECRET");
    }

    private async Task<string[]> SwaggerPathsAsync(string document)
    {
        var client = _factory.CreateClient();

        var response = await client.GetAsync($"/swagger/{document}/swagger.json");

        response.StatusCode.Should().Be(HttpStatusCode.OK);
        using var json = JsonDocument.Parse(await response.Content.ReadAsStringAsync());
        return json.RootElement.GetProperty("paths").EnumerateObject().Select(p => p.Name).ToArray();
    }
}
