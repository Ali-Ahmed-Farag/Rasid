using Rasid.Infrastructure.Pii;

namespace Rasid.Api.Extensions;

public static class PiiStartupExtensions
{
    /// <summary>
    /// Production refuses to start when patterns.json is missing or invalid (fail-fast).
    /// Elsewhere the API starts and the scrubber fails closed on first use (D13).
    /// The message carries a pattern id and a category only, never regex text.
    /// </summary>
    public static void ValidatePiiPatterns(this WebApplication app)
    {
        var provider = app.Services.GetRequiredService<PiiPatternsProvider>();

        if (app.Environment.IsProduction() && !provider.IsLoaded)
        {
            throw new InvalidOperationException(
                $"PII patterns could not be loaded ({provider.LoadError}). Set RASID_PII_PATTERNS_PATH to a valid patterns.json.");
        }
    }
}