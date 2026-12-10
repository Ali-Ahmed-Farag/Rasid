using Rasid.Domain.Enums;
using Rasid.Domain.ValueObjects;

namespace Rasid.Domain.Entities;

/// <summary>
/// نتيجة الفحص المكتمل (علاقة واحد لواحد مع Scan، مفتاحها هو ScanId). الملخص والأسباب
/// بيستحملوا لغتين أو لغة واحدة (قرار D3)، بشرط إن النتيجة كلها بنفس مجموعة اللغات.
/// </summary>
public class ScanResult
{
    public const int MaxSummaryLength = 280;

    public const int MaxReasonLength = 160;

    public const int MaxReasons = 5;

    public const int MaxOcrTextLength = 20_000;

    private ScanResult()
    {
        // لـ EF Core.
    }

    public Guid ScanId { get; private set; }

    public Verdict Verdict { get; private set; }

    /// <summary>null مسموح مع Verdict.Unsure بس.</summary>
    public Category? Category { get; private set; }

    /// <summary>من 0 لـ 1.</summary>
    public decimal Confidence { get; private set; }

    public LocalizedText Summary { get; private set; } = null!;

    public IReadOnlyList<LocalizedText> Reasons { get; private set; } = [];

    public ExtractedData Extracted { get; private set; } = ExtractedData.Empty;

    public AgentStatuses Agents { get; private set; } = null!;

    /// <summary>داخلي: ما بيترجعش للعميل ولا بيتسجل. مقصوص عند MaxOcrTextLength.</summary>
    public string? OcrText { get; private set; }

    public static ScanResult Create(
        Guid scanId,
        Verdict verdict,
        Category? category,
        decimal confidence,
        LocalizedText summary,
        IEnumerable<LocalizedText> reasons,
        ExtractedData? extracted,
        AgentStatuses agents,
        string? ocrText)
    {
        ArgumentNullException.ThrowIfNull(summary);
        ArgumentNullException.ThrowIfNull(reasons);
        ArgumentNullException.ThrowIfNull(agents);

        if (scanId == Guid.Empty)
        {
            throw new ArgumentException("ScanId is required.", nameof(scanId));
        }

        if (confidence is < 0m or > 1m)
        {
            throw new ArgumentOutOfRangeException(nameof(confidence), confidence, "Confidence must be between 0 and 1.");
        }

        if (category is null && verdict != Verdict.Unsure)
        {
            throw new ArgumentException("Category can be null only when the verdict is Unsure.", nameof(category));
        }

        if (!agents.IsFinal)
        {
            throw new ArgumentException("A stored result needs final agent statuses (no Pending or Running).", nameof(agents));
        }

        if (summary.LongestLength() > MaxSummaryLength)
        {
            throw new ArgumentException($"Summary is at most {MaxSummaryLength} characters per language.", nameof(summary));
        }

        var reasonList = reasons.ToArray();

        if (reasonList.Length > MaxReasons)
        {
            throw new ArgumentException($"At most {MaxReasons} reasons are allowed.", nameof(reasons));
        }

        foreach (var reason in reasonList)
        {
            if (reason.LongestLength() > MaxReasonLength)
            {
                throw new ArgumentException($"A reason is at most {MaxReasonLength} characters per language.", nameof(reasons));
            }

            if (!reason.Languages.SequenceEqual(summary.Languages))
            {
                throw new ArgumentException(
                    "The summary and every reason must have the same set of languages.",
                    nameof(reasons));
            }
        }

        return new ScanResult
        {
            ScanId = scanId,
            Verdict = verdict,
            Category = category,
            Confidence = confidence,
            Summary = summary,
            Reasons = reasonList,
            Extracted = extracted ?? ExtractedData.Empty,
            Agents = agents,
            OcrText = TruncateOcr(ocrText),
        };
    }

    /// <summary>القص بالـ code points (مش UTF-16) عشان ما نقطعش حرف في نصه.</summary>
    private static string? TruncateOcr(string? ocrText)
    {
        if (ocrText is null || LocalizedText.CountCodePoints(ocrText) <= MaxOcrTextLength)
        {
            return ocrText;
        }

        var builder = new System.Text.StringBuilder(ocrText.Length);
        var count = 0;

        foreach (var rune in ocrText.EnumerateRunes())
        {
            if (count == MaxOcrTextLength)
            {
                break;
            }

            builder.Append(rune.ToString());
            count++;
        }

        return builder.ToString();
    }
}