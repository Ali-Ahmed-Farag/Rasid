using Microsoft.Extensions.Options;
using Rasid.Application.Options;

namespace Rasid.Api.Extensions;

public static class TrendStartupExtensions
{
    /// <summary>
    /// Production refuses to start with missing or weak trend keys (D23). Elsewhere the API starts and
    /// scan completion fails until the keys are set (D35). Secrets are never logged.
    /// </summary>
    public static void ValidateTrendKeys(this WebApplication app)
    {
        var error = app.Services.GetRequiredService<IOptions<TrendOptions>>().Value.GetError();

        if (error is null)
        {
            return;
        }

        app.Logger.LogWarning("Trend keys are not usable {ErrorCode}", error);

        if (app.Environment.IsProduction())
        {
            throw new InvalidOperationException($"Trend keys could not be used: {error}");
        }
    }
}
