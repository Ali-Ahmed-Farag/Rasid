namespace Rasid.Application.Options;

/// <summary>
/// Service key for /internal/* (RASID_INTERNAL_SERVICE_KEY). It differs from the AI key and is never logged.
/// </summary>
public sealed class InternalAuthOptions
{
    public const string SectionName = "InternalAuth";

    public string ServiceKey { get; set; } = string.Empty;
}
