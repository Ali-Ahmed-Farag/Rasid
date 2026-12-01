using System.Collections.Concurrent;
using Serilog.Core;
using Serilog.Events;

namespace Rasid.Api.IntegrationTests.TestSupport;

/// <summary>sink في الذاكرة بيلتقط أحداث اللوج عشان نتأكد إن مفيش محتوى بيتسجل.</summary>
public sealed class InMemoryLogSink : ILogEventSink
{
    private readonly ConcurrentQueue<LogEvent> _events = new();

    public IReadOnlyCollection<LogEvent> Events => _events.ToArray();

    public void Emit(LogEvent logEvent) => _events.Enqueue(logEvent);
}
