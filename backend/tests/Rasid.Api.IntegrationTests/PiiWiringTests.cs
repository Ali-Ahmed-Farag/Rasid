using Microsoft.AspNetCore.Builder;
using Microsoft.Extensions.DependencyInjection;
using Rasid.Api.Extensions;
using Rasid.Api.IntegrationTests.TestSupport;
using Rasid.Api.Logging;
using Rasid.Application.Interfaces;
using Rasid.Application.Options;
using Rasid.Infrastructure;
using Rasid.Infrastructure.Pii;
using Serilog;
using Serilog.Events;

namespace Rasid.Api.IntegrationTests;

public class PiiWiringTests
{
    private static List<LogEvent> StartupEvents(string patternsPath)
    {
        var sink = new InMemoryLogSink();
        var logger = new LoggerConfiguration()
            .MinimumLevel.Information()
            .WriteTo.Sink(new AllowlistLogEventSink(sink))
            .CreateLogger();

        var builder = WebApplication.CreateBuilder(new WebApplicationOptions { EnvironmentName = "Development" });
        builder.Host.UseSerilog(logger);
        builder.Services.Configure<PiiOptions>(o => o.PatternsPath = patternsPath);
        builder.Services.AddSingleton<PiiPatternsProvider>();

        using var app = builder.Build();
        app.ValidatePiiPatterns();

        return sink.Events.ToList();
    }

    [Fact]
    public void Startup_logs_the_patterns_version_and_nothing_else_sensitive()
    {
        var events = StartupEvents(PiiTestPaths.PatternsPath);

        var loaded = events.Single(e => e.RenderMessage().Contains("PII patterns loaded"));
        ((ScalarValue)loaded.Properties["PatternsVersion"]).Value.Should().Be("1.3.0");

        foreach (var key in loaded.Properties.Keys)
        {
            AllowlistLogEventSink.AllowedProperties.Contains(key).Should().BeTrue();
        }
    }

    [Fact]
    public void Startup_logs_an_error_code_without_regex_text_when_loading_fails()
    {
        var path = Path.Combine(Path.GetTempPath(), $"pii-bad-{Guid.NewGuid():N}.json");
        File.WriteAllText(path, "{ not json SECRET-CONTENT");

        try
        {
            var events = StartupEvents(path);

            var failed = events.Single(e => e.RenderMessage().Contains("PII patterns not loaded"));
            ((ScalarValue)failed.Properties["ErrorCode"]).Value.Should().Be("patterns_json_invalid");

            foreach (var logEvent in events)
            {
                logEvent.RenderMessage().Should().NotContain("SECRET-CONTENT");
            }
        }
        finally
        {
            File.Delete(path);
        }
    }

    [Fact]
    public void The_scrubber_resolves_from_the_container_and_redacts()
    {
        var services = new ServiceCollection();
        services.AddOptions();
        services.Configure<PiiOptions>(o => o.PatternsPath = PiiTestPaths.PatternsPath);
        services.AddInfrastructure();

        using var provider = services.BuildServiceProvider();

        var scrubber = provider.GetRequiredService<IScrubber>();

        scrubber.Should().BeOfType<Scrubber>();
        scrubber.Scrub("call 01012345678 today").Text.Should().Be("call [PHONE] today");
        provider.GetRequiredService<IPiiPatternsProvider>().IsLoaded.Should().BeTrue();
    }
}
