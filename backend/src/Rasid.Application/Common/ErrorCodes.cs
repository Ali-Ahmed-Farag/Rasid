using System.Reflection;

namespace Rasid.Application.Common;

public static class ErrorCodes
{
    public const string ValidationError = "validation_error";
    public const string Unauthorized = "unauthorized";
    public const string Forbidden = "forbidden";
    public const string NotFound = "not_found";
    public const string ModelQualityUnavailable = "model_quality_unavailable";
    public const string Conflict = "conflict";
    public const string FileTooLarge = "file_too_large";
    public const string UnsupportedMediaType = "unsupported_media_type";
    public const string ImageUnsupported = "image_unsupported";
    public const string PiiScrubFailed = "pii_scrub_failed";
    public const string RateLimited = "rate_limited";
    public const string InternalError = "internal_error";
    public const string AiUnavailable = "ai_unavailable";
    public const string AiTimeout = "ai_timeout";

    /// <summary>كل الأكواد المعرّفة أعلاه (للاختبارات: كل كود لازم له status).</summary>
    public static IReadOnlyList<string> All { get; } = typeof(ErrorCodes)
        .GetFields(BindingFlags.Public | BindingFlags.Static)
        .Where(f => f.IsLiteral && f.FieldType == typeof(string))
        .Select(f => (string)f.GetRawConstantValue()!)
        .ToArray();
}