using Rasid.Application.Interfaces;

namespace Rasid.Api.Security;

/// <summary>
/// D19: at most one service.key_failed audit row per source per minute, so bulk attempts cannot fill the table.
/// </summary>
public sealed class ServiceKeyFailureThrottle
{
    private const int PruneAt = 1000;

    private static readonly TimeSpan Window = TimeSpan.FromMinutes(1);

    private readonly Dictionary<string, DateTime> _lastWritten = new(StringComparer.Ordinal);
    private readonly object _gate = new();
    private readonly IClock _clock;

    public ServiceKeyFailureThrottle(IClock clock)
    {
        _clock = clock;
    }

    public bool TryAcquire(string source)
    {
        lock (_gate)
        {
            var now = _clock.UtcNow;

            if (_lastWritten.TryGetValue(source, out var last) && now - last < Window)
            {
                return false;
            }

            if (_lastWritten.Count >= PruneAt)
            {
                foreach (var stale in _lastWritten.Where(x => now - x.Value >= Window).Select(x => x.Key).ToList())
                {
                    _lastWritten.Remove(stale);
                }
            }

            _lastWritten[source] = now;
            return true;
        }
    }
}
