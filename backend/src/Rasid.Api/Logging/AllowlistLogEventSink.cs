using Serilog.Core;
using Serilog.Events;

namespace Rasid.Api.Logging;

/// <summary>
/// بيعدّي بس الحقول المسموحة (BD-84) ويشيل أي property تانية قبل ما توصل للـ sink الفعلي.
/// </summary>
public sealed class AllowlistLogEventSink : ILogEventSink
{
    public static readonly IReadOnlySet<string> AllowedProperties = new HashSet<string>(StringComparer.OrdinalIgnoreCase)
    {
        "traceId",
        "route",
        "status",
        "durationMs",
        "userRole",
        "scanStatus",
        "errorCode",
        "patternsVersion",
    };

    private readonly ILogEventSink _inner;

    public AllowlistLogEventSink(ILogEventSink inner)
    {
        _inner = inner;
    }

    public void Emit(LogEvent logEvent)
    {
        var allowed = logEvent.Properties
            .Where(p => AllowedProperties.Contains(p.Key))
            .Select(p => new LogEventProperty(p.Key, p.Value))
            .ToArray();

        _inner.Emit(new LogEvent(
            logEvent.Timestamp,
            logEvent.Level,
            logEvent.Exception,
            logEvent.MessageTemplate,
            allowed));
    }
}
