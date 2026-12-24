using Rasid.Api.IntegrationTests.TestSupport;
using Rasid.Api.Security;

namespace Rasid.Api.IntegrationTests;

public sealed class ServiceKeyFailureThrottleTests
{
    [Fact]
    public void It_allows_one_per_source_per_minute()
    {
        var clock = new FakeClock(new DateTime(2026, 12, 24, 10, 0, 0, DateTimeKind.Utc));
        var throttle = new ServiceKeyFailureThrottle(clock);

        throttle.TryAcquire("10.0.0.1").Should().BeTrue();
        throttle.TryAcquire("10.0.0.1").Should().BeFalse();
        throttle.TryAcquire("10.0.0.2").Should().BeTrue();

        clock.UtcNow = clock.UtcNow.AddSeconds(59);
        throttle.TryAcquire("10.0.0.1").Should().BeFalse();

        clock.UtcNow = clock.UtcNow.AddSeconds(1);
        throttle.TryAcquire("10.0.0.1").Should().BeTrue();
    }
}
