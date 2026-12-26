using System.Text.Json;
using Rasid.Domain.Entities;

namespace Rasid.Application.Options;

/// <summary>
/// Trends settings (RASID_TREND_HMAC_KEYS, RASID_TREND_HMAC_CURRENT). The keys are secrets and are never logged.
/// </summary>
public sealed class TrendOptions
{
    public const string SectionName = "Trends";

    public const int MinSecretLength = 32;

    public const int DefaultMinK = 5;

    public const int LowestMinK = 3;

    /// <summary>A domain is shown only when its total for the period reaches this (RASID_TRENDS_MIN_K).</summary>
    public int MinK { get; set; } = DefaultMinK;

    public string HmacCurrent { get; set; } = string.Empty;

    /// <summary>Key version to secret. Old versions are kept so a scan is never counted twice.</summary>
    public Dictionary<string, string> HmacKeys { get; set; } = new(StringComparer.Ordinal);

    /// <summary>
    /// Why the keys cannot be used, or null when they are fine. The message never holds a secret.
    /// </summary>
    public string? GetError()
    {
        if (string.IsNullOrWhiteSpace(HmacCurrent) || !HmacKeys.ContainsKey(HmacCurrent))
        {
            return "RASID_TREND_HMAC_CURRENT must name a key in RASID_TREND_HMAC_KEYS.";
        }

        if (HmacKeys.Keys.Any(x => string.IsNullOrWhiteSpace(x) || x.Length > TrendIngestionLedger.MaxKeyVersionLength))
        {
            return $"A trend key version is 1 to {TrendIngestionLedger.MaxKeyVersionLength} characters.";
        }

        if (HmacKeys.Values.Any(x => string.IsNullOrWhiteSpace(x) || x.Length < MinSecretLength))
        {
            return $"A trend HMAC secret is at least {MinSecretLength} characters.";
        }

        return null;
    }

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
