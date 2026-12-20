namespace Rasid.Application.Options;

public sealed class PiiOptions
{
    public const string SectionName = "Pii";

    /// <summary>
    /// Path to patterns.json. Empty means "not configured": in Production the API refuses to start,
    /// elsewhere the scrubber fails closed on first use (D13).
    /// </summary>
    public string PatternsPath { get; set; } = string.Empty;

    /// <summary>Path to cases.json (used by tests and the parity gate, never by request handling).</summary>
    public string CasesPath { get; set; } = string.Empty;
}