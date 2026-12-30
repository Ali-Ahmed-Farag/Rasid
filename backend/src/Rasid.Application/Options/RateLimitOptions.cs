namespace Rasid.Application.Options;

/// <summary>Request limits (BD-16). The defaults are the contract values.</summary>
public sealed class RateLimitOptions
{
    public const string SectionName = "RateLimiting";

    public bool Enabled { get; set; } = true;

    public int ScansPerMinute { get; set; } = 10;

    public int ScansPerDay { get; set; } = 200;

    public int ImagesPerMinute { get; set; } = 5;

    public int AuthPerMinutePerIp { get; set; } = 10;

    public int RefreshPerMinute { get; set; } = 30;

    public int ReportsPerHour { get; set; } = 10;

    public int AlertsPublicPerMinute { get; set; } = 60;
}
