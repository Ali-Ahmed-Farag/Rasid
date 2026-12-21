using Rasid.Infrastructure.Pii;

namespace Rasid.Api.Extensions;

public static class PiiStartupExtensions
{
    /// <summary>
    /// Production refuses to start when patterns.json is missing or invalid (fail-fast).
    /// Elsewhere the API starts and the scrubber fails closed on first use (D13).
    /// Logs patternsVersion on success, or errorCode (pattern id + category only) on failure: never regex text or content.
    /// </summary>
    public static void ValidatePiiPatterns(this WebApplication app)
    {
        var provider = app.Services.GetRequiredService<PiiPatternsProvider>();

        if (provider.IsLoaded)
        {
            app.Logger.LogInformation("PII patterns loaded {PatternsVersion}", provider.PatternsVersion);
            return;
        }

        app.Logger.LogWarning("PII patterns not loaded {ErrorCode}", provider.LoadError);

        if (app.Environment.IsProduction())
        {
            throw new InvalidOperationException(
                $"PII patterns could not be loaded ({provider.LoadError}). Set RASID_PII_PATTERNS_PATH to a valid patterns.json.");
        }
    }
}