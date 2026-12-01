using Rasid.Application.Common;

namespace Rasid.Api.Middleware;

/// <summary>جدول كود الخطأ ← HTTP status (Implementation Reference قسم 13.2).</summary>
public static class ErrorHttpMapping
{
    public static IReadOnlyDictionary<string, int> Statuses { get; } = new Dictionary<string, int>
    {
        [ErrorCodes.ValidationError] = StatusCodes.Status400BadRequest,
        [ErrorCodes.Unauthorized] = StatusCodes.Status401Unauthorized,
        [ErrorCodes.Forbidden] = StatusCodes.Status403Forbidden,
        [ErrorCodes.NotFound] = StatusCodes.Status404NotFound,
        [ErrorCodes.ModelQualityUnavailable] = StatusCodes.Status404NotFound,
        [ErrorCodes.Conflict] = StatusCodes.Status409Conflict,
        [ErrorCodes.FileTooLarge] = StatusCodes.Status413PayloadTooLarge,
        [ErrorCodes.UnsupportedMediaType] = StatusCodes.Status415UnsupportedMediaType,
        [ErrorCodes.ImageUnsupported] = StatusCodes.Status422UnprocessableEntity,
        [ErrorCodes.PiiScrubFailed] = StatusCodes.Status422UnprocessableEntity,
        [ErrorCodes.RateLimited] = StatusCodes.Status429TooManyRequests,
        [ErrorCodes.InternalError] = StatusCodes.Status500InternalServerError,
        [ErrorCodes.AiUnavailable] = StatusCodes.Status503ServiceUnavailable,
        [ErrorCodes.AiTimeout] = StatusCodes.Status504GatewayTimeout,
    };

    /// <summary>كود مش معروف = 500 (مش بنكشف تفاصيل).</summary>
    public static int StatusFor(string code) =>
        Statuses.TryGetValue(code, out var status)
            ? status
            : StatusCodes.Status500InternalServerError;
}