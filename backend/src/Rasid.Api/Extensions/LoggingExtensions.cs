using Rasid.Api.Logging;
using Serilog;
using Serilog.Events;

namespace Rasid.Api.Extensions;

public static class LoggingExtensions
{
    public static IHostBuilder UseRasidSerilog(this IHostBuilder host)
    {
        return host.UseSerilog((_, configuration) =>
        {
            configuration
                .MinimumLevel.Information()
                .MinimumLevel.Override("Microsoft", LogEventLevel.Warning)
                .MinimumLevel.Override("System", LogEventLevel.Warning);

            var console = new LoggerConfiguration()
                .WriteTo.Console(
                    outputTemplate: "[{Timestamp:HH:mm:ss} {Level:u3}] {Message:lj} {Properties:j}{NewLine}{Exception}")
                .CreateLogger();

            // كل اللوج بيعدّي على الـ allowlist قبل ما يوصل لأي sink (BD-84).
            configuration.WriteTo.Sink(new AllowlistLogEventSink(console));
        });
    }
}
