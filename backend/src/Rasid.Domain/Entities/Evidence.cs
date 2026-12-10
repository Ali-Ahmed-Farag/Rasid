using Rasid.Domain.Common;
using Rasid.Domain.Enums;

namespace Rasid.Domain.Entities;

/// <summary>
/// مصدر دليل على النتيجة (BD-33). ThreatFeed لازم رابط. ModelAnalysis وUserReports من غير رابط.
/// FactCheck وKnowledgeBase الرابط اختياري. العنوان ThreatFeed/FactCheck/KnowledgeBase بلغة المصدر.
/// </summary>
public class Evidence : BaseEntity
{
    public const int MaxTitleLength = 300;

    public const int MaxUrlLength = 2048;

    /// <summary>أقصى 8 مصادر لكل فحص (الترتيب من 0 لـ 7).</summary>
    public const int MaxOrdinal = 7;

    private Evidence()
    {
        // لـ EF Core.
    }

    public Guid ScanId { get; private set; }

    public SourceType Type { get; private set; }

    public string Title { get; private set; } = string.Empty;

    public string? Url { get; private set; }

    public int Ordinal { get; private set; }

    public static Evidence Create(Guid scanId, SourceType type, string title, string? url, int ordinal)
    {
        if (scanId == Guid.Empty)
        {
            throw new ArgumentException("ScanId is required.", nameof(scanId));
        }

        if (string.IsNullOrWhiteSpace(title))
        {
            throw new ArgumentException("Title is required.", nameof(title));
        }

        var trimmedTitle = title.Trim();

        // الحد على UTF-16 لأنه حد العمود nvarchar(300).
        if (trimmedTitle.Length > MaxTitleLength)
        {
            throw new ArgumentException($"Title is at most {MaxTitleLength} characters.", nameof(title));
        }

        if (ordinal is < 0 or > MaxOrdinal)
        {
            throw new ArgumentOutOfRangeException(nameof(ordinal), ordinal, $"Ordinal must be between 0 and {MaxOrdinal}.");
        }

        var trimmedUrl = string.IsNullOrWhiteSpace(url) ? null : url.Trim();

        switch (type)
        {
            case SourceType.ThreatFeed when trimmedUrl is null:
                throw new ArgumentException("A ThreatFeed source needs a URL.", nameof(url));

            case SourceType.ModelAnalysis or SourceType.UserReports when trimmedUrl is not null:
                throw new ArgumentException($"A {type} source has no URL.", nameof(url));
        }

        if (trimmedUrl is not null && !IsValidUrl(trimmedUrl))
        {
            throw new ArgumentException("URL must be an absolute http/https address (at most 2048 characters).", nameof(url));
        }

        return new Evidence
        {
            ScanId = scanId,
            Type = type,
            Title = trimmedTitle,
            Url = trimmedUrl,
            Ordinal = ordinal,
        };
    }

    private static bool IsValidUrl(string url) =>
        url.Length <= MaxUrlLength
        && Uri.TryCreate(url, UriKind.Absolute, out var uri)
        && (uri.Scheme == Uri.UriSchemeHttp || uri.Scheme == Uri.UriSchemeHttps);
}