using Rasid.Application.Interfaces;

namespace Rasid.Infrastructure.Tests.TestSupport;

public sealed class FakeClock : IClock
{
    public FakeClock(DateTime utcNow)
    {
        UtcNow = utcNow;
    }

    public DateTime UtcNow { get; set; }
}
