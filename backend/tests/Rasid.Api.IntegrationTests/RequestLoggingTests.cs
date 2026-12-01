using System.Net.Http.Headers;
using System.Text;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Hosting;
using Microsoft.AspNetCore.TestHost;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Hosting;
using Rasid.Api.IntegrationTests.TestSupport;
using Rasid.Api.Logging;
using Rasid.Api.Middleware;
using Serilog;
using Serilog.Events;

namespace Rasid.Api.IntegrationTests;

/// <summary>
/// بيختبر RequestLoggingMiddleware + AllowlistLogEventSink الحقيقيين في host معزول،
/// وبيلتقط اللوج في الذاكرة بعد الـ allowlist.
/// </summary>
public class RequestLoggingTests
{
    private static async Task<List<LogEvent>> RunAsync(Func<HttpClient, Task> act)
    {
        var sink = new InMemoryLogSink();
        var logger = new LoggerConfiguration()
            .MinimumLevel.Information()
            .MinimumLevel.Override("Microsoft", LogEventLevel.Warning)
            .WriteTo.Sink(new AllowlistLogEventSink(sink))
            .CreateLogger();

        using var host = await new HostBuilder()
            .UseSerilog(logger)
            .ConfigureWebHost(web => web
                .UseTestServer()
                .ConfigureServices(services => services.AddRouting())
                .Configure(app =>
                {
                    app.UseMiddleware<RequestLoggingMiddleware>();
                    app.UseMiddleware<ExceptionHandlingMiddleware>();
                    app.UseRouting();
                    app.UseEndpoints(endpoints =>
                    {
                        endpoints.MapGet("/api/items/{id}", () => "ok");
                        endpoints.MapPost("/api/echo", () => "ok");
                    });
                }))
            .StartAsync();

        await act(host.GetTestClient());

        return sink.Events.ToList();
    }

    private static List<LogEvent> RequestEvents(IEnumerable<LogEvent> events) =>
        events.Where(e => e.Properties.ContainsKey("Route")).ToList();

    [Fact]
    public async Task Logs_contain_no_request_content()
    {
        var events = await RunAsync(async client =>
        {
            client.DefaultRequestHeaders.Authorization = new AuthenticationHeaderValue("Bearer", "SECRET-TOKEN");
            await client.GetAsync("/api/items/1?q=SECRET-QUERY");
            await client.PostAsync("/api/echo", new StringContent("SECRET-BODY", Encoding.UTF8, "text/plain"));
            await client.GetAsync("/no/such/SECRET-PATH");
        });

        RequestEvents(events).Should().HaveCount(3);

        foreach (var logEvent in events)
        {
            var text = logEvent.RenderMessage()
                       + " " + string.Join(" ", logEvent.Properties.Values.Select(v => v.ToString()))
                       + " " + logEvent.Exception;

            text.Should().NotContain("SECRET");
        }
    }

    [Fact]
    public async Task Logs_the_route_pattern_status_duration_and_trace_id()
    {
        var events = await RunAsync(async client =>
        {
            await client.GetAsync("/api/items/42");
            await client.GetAsync("/no/such/path");
        });

        var requests = RequestEvents(events);
        requests.Should().HaveCount(2);

        var matched = requests[0];
        ((ScalarValue)matched.Properties["Route"]).Value.Should().Be("/api/items/{id}");
        ((ScalarValue)matched.Properties["Status"]).Value.Should().Be(200);
        matched.Properties.Should().ContainKey("DurationMs");
        matched.Properties.Should().ContainKey("TraceId");

        var unmatched = requests[1];
        ((ScalarValue)unmatched.Properties["Route"]).Value.Should().Be("unmatched");
        ((ScalarValue)unmatched.Properties["Status"]).Value.Should().Be(404);
    }

    [Fact]
    public async Task Log_events_carry_only_allowlisted_properties()
    {
        var events = await RunAsync(async client =>
        {
            await client.GetAsync("/api/items/1");
            await client.PostAsync("/api/echo", new StringContent("body"));
        });

        events.Should().NotBeEmpty();

        foreach (var logEvent in events)
        {
            foreach (var key in logEvent.Properties.Keys)
            {
                AllowlistLogEventSink.AllowedProperties.Contains(key)
                    .Should().BeTrue("property {0} is not in the allowlist", key);
            }
        }
    }
}
