namespace Rasid.Application.Options;

public sealed class ScanOptions
{
    public const string SectionName = "Scan";

    public const int DefaultTextMaxChars = 4000;

    public const int DefaultLinkMaxChars = 2048;

    public int DeadlineTextSeconds { get; set; } = 28;

    public int DeadlineImageSeconds { get; set; } = 85;

    public int LeaseSeconds { get; set; } = 30;

    public int HeartbeatSeconds { get; set; } = 10;

    public int MaxAttempts { get; set; } = 2;

    public int RetryBackoffSeconds { get; set; } = 2;

    public int ConcurrencyText { get; set; } = 2;

    public int ConcurrencyImage { get; set; } = 1;

    public int TextMaxChars { get; set; } = DefaultTextMaxChars;

    public int LinkMaxChars { get; set; } = DefaultLinkMaxChars;
}