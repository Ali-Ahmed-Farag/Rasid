using System.Text.Json;

namespace Rasid.Application.Options;

/// <summary>
/// Trends settings (RASID_TREND_HMAC_KEYS, RASID_TREND_HMAC_CURRENT). The keys are secrets and are never logged.
/// </summary>
public sealed class TrendOptions
{
    public const string SectionName = "Trends";

    public string HmacCurrent { get; set; } = string.Empty;

    /// <summary>Key version to secret. Old versions are kept so a scan is never counted twice.</summary>
    public Dictionary<string, string> HmacKeys { get; set; } = new(StringComparer.Ordinal);

    /// <summary>
    /// Parses the JSON object of RASID_TREND_HMAC_KEYS. Invalid input gives no keys, so the secret
    /// never ends up in an exception message.
    /// </summary>
    public static Dictionary<string, string> ParseKeys(string json)
    {
        try
        {
            var keys = JsonSerializer.Deserialize<Dictionary<string, string>>(json);

            return keys is null
                ? new(StringComparer.Ordinal)
                : new(keys, StringComparer.Ordinal);
        }
        catch (JsonException)
        {
            return new(StringComparer.Ordinal);
        }
    }
}
