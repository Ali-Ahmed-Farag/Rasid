using System.Text.Json;
using Rasid.Application.Common;
using Rasid.Application.Common.Exceptions;
using Rasid.Application.DTOs.Ai;
using Rasid.Application.DTOs.Scans;
using Rasid.Application.Interfaces;
using Rasid.Domain.Entities;
using Rasid.Domain.Enums;
using Rasid.Domain.ValueObjects;

namespace Rasid.Application.Services;

/// <summary>
/// تحقق صارم من رد rasid-ai قبل الحفظ (BD-24، Spec 10.3، BD-27، BD-33، CHG-10).
/// رسائل الاستثناء فيها اسم الحقل بس، عمرها ما بتحتوي قيمة من الرد (ممنوع تسريب المحتوى).
/// </summary>
public sealed class AiResultValidator : IAiResultValidator
{
    public const int MaxSources = 8;

    public const int MaxTitleLength = 300;

    public const int MaxUrlLength = 2048;

    public const int MaxOcrTextLength = 20_000;

    private enum Shape
    {
        Plain,
        Map,
    }

    public ValidatedAiResult Validate(AiAnalysisResult? result, InputType inputType)
    {
        if (result is null)
        {
            throw Invalid("body");
        }

        var verdict = ParseEnum<Verdict>(result.Verdict, "verdict");

        Category? category = result.Category is null ? null : ParseEnum<Category>(result.Category, "category");

        if (category is null && verdict != Verdict.Unsure)
        {
            throw Invalid("category");
        }

        if (result.Confidence is not { } confidence || confidence < 0m || confidence > 1m)
        {
            throw Invalid("confidence");
        }

        var agents = ParseAgents(result.Agents);

        var (summary, summaryShape) = ParseLocalized(result.Summary, "summary", ScanResult.MaxSummaryLength);

        var reasons = ParseReasons(result.Reasons, summary, summaryShape);

        var sources = ParseSources(result.Sources);

        var extracted = ParseExtracted(result.Extracted);

        if (inputType != InputType.Image && result.OcrText is not null)
        {
            throw Invalid("ocrText");
        }

        if (result.OcrText is { } ocrText && LocalizedText.CountCodePoints(ocrText) > MaxOcrTextLength)
        {
            throw Invalid("ocrText (too long)");
        }

        return new ValidatedAiResult(verdict, category, confidence, summary, reasons, sources, extracted, agents, result.OcrText);
    }

    private static AiCallException Invalid(string field) =>
        new(ErrorCodes.InternalError, false, $"Invalid AI response: {field}.");

    private static T ParseEnum<T>(string? value, string field)
        where T : struct, Enum
    {
        // TryParse بيقبل أرقام وقيم مدمجة ("1" أو "A,B")، فنقبل حروف بس ونتأكد إنها اسم معرّف.
        if (string.IsNullOrEmpty(value)
            || !value.All(char.IsLetter)
            || !Enum.TryParse<T>(value, false, out var parsed)
            || !Enum.IsDefined(parsed))
        {
            throw Invalid(field);
        }

        return parsed;
    }

    private static AgentStatuses ParseAgents(AiAgentsDto? agents)
    {
        if (agents is null)
        {
            throw Invalid("agents");
        }

        var statuses = new AgentStatuses(
            ParseEnum<AgentStatus>(agents.MessageAnalyzer, "agents.messageAnalyzer"),
            ParseEnum<AgentStatus>(agents.LinkChecker, "agents.linkChecker"),
            ParseEnum<AgentStatus>(agents.FactResearcher, "agents.factResearcher"),
            ParseEnum<AgentStatus>(agents.VerdictWriter, "agents.verdictWriter"));

        if (!statuses.IsFinal)
        {
            throw Invalid("agents (non-final status)");
        }

        return statuses;
    }

    private static (LocalizedText Text, Shape Shape) ParseLocalized(JsonElement? element, string field, int maxLength)
    {
        if (element is not { } value)
        {
            throw Invalid(field);
        }

        LocalizedText text;
        Shape shape;

        switch (value.ValueKind)
        {
            case JsonValueKind.String:
            {
                var plain = value.GetString();

                if (string.IsNullOrWhiteSpace(plain))
                {
                    throw Invalid(field);
                }

                text = LocalizedText.Single(LocalizedText.Arabic, plain);
                shape = Shape.Plain;
                break;
            }

            case JsonValueKind.Object:
            {
                var pairs = new List<KeyValuePair<string, string>>();

                foreach (var property in value.EnumerateObject())
                {
                    // المفتاح لازم يكون ar أو en بالظبط (مش en-US ولا أي لغة تانية).
                    if (property.Name is not (LocalizedText.Arabic or LocalizedText.English)
                        || property.Value.ValueKind != JsonValueKind.String)
                    {
                        throw Invalid(field);
                    }

                    pairs.Add(new KeyValuePair<string, string>(property.Name, property.Value.GetString() ?? string.Empty));
                }

                try
                {
                    text = LocalizedText.Create(pairs);
                }
                catch (ArgumentException)
                {
                    throw Invalid(field);
                }

                shape = Shape.Map;
                break;
            }

            default:
                throw Invalid(field);
        }

        if (text.LongestLength() > maxLength)
        {
            throw Invalid($"{field} (too long)");
        }

        return (text, shape);
    }

    private static IReadOnlyList<LocalizedText> ParseReasons(
        IReadOnlyList<JsonElement>? reasons,
        LocalizedText summary,
        Shape summaryShape)
    {
        if (reasons is null)
        {
            throw Invalid("reasons");
        }

        if (reasons.Count > ScanResult.MaxReasons)
        {
            throw Invalid("reasons (too many)");
        }

        var list = new List<LocalizedText>(reasons.Count);

        foreach (var element in reasons)
        {
            var (text, shape) = ParseLocalized(element, "reasons", ScanResult.MaxReasonLength);

            // D6: خلط الشكلين (نص عادي مع {ar,en}) بين الملخص والأسباب مرفوض.
            if (shape != summaryShape)
            {
                throw Invalid("summary/reasons (mixed shapes)");
            }

            // CHG-10: نفس مجموعة اللغات في الملخص وكل الأسباب.
            if (!text.Languages.SequenceEqual(summary.Languages))
            {
                throw Invalid("reasons (language mismatch)");
            }

            list.Add(text);
        }

        return list;
    }

    private static IReadOnlyList<SourceDto> ParseSources(IReadOnlyList<AiSourceDto?>? sources)
    {
        if (sources is null)
        {
            throw Invalid("sources");
        }

        if (sources.Count > MaxSources)
        {
            throw Invalid("sources (too many)");
        }

        var list = new List<SourceDto>(sources.Count);

        foreach (var source in sources)
        {
            if (source is null)
            {
                throw Invalid("sources");
            }

            var type = ParseEnum<SourceType>(source.Type, "sources.type");

            if (string.IsNullOrWhiteSpace(source.Title) || LocalizedText.CountCodePoints(source.Title.Trim()) > MaxTitleLength)
            {
                throw Invalid("sources.title");
            }

            string? url = source.Url;

            switch (type)
            {
                case SourceType.ThreatFeed:
                    // BD-33: الرابط إلزامي ومطلق http/https.
                    if (url is null || !IsAbsoluteHttpUrl(url))
                    {
                        throw Invalid("sources.url");
                    }

                    break;

                case SourceType.FactCheck:
                case SourceType.KnowledgeBase:
                    if (url is not null && !IsAbsoluteHttpUrl(url))
                    {
                        throw Invalid("sources.url");
                    }

                    break;

                default:
                    // ModelAnalysis وUserReports: لازم null.
                    if (url is not null)
                    {
                        throw Invalid("sources.url");
                    }

                    break;
            }

            list.Add(new SourceDto(type, source.Title.Trim(), url?.Trim()));
        }

        return list;
    }

    private static ExtractedData ParseExtracted(AiExtractedDto? extracted)
    {
        if (extracted is null)
        {
            throw Invalid("extracted");
        }

        var claims = ParseStrings(extracted.Claims, ExtractedData.MaxClaims, "extracted.claims", false);
        var links = ParseStrings(extracted.Links, ExtractedData.MaxLinks, "extracted.links", true);
        var phones = ParseStrings(extracted.Phones, ExtractedData.MaxPhones, "extracted.phones", false);
        var entities = ParseStrings(extracted.Entities, ExtractedData.MaxEntities, "extracted.entities", false);

        try
        {
            return ExtractedData.Create(claims, links, phones, entities);
        }
        catch (ArgumentException)
        {
            throw Invalid("extracted");
        }
    }

    private static string[] ParseStrings(IReadOnlyList<string?>? items, int max, string field, bool urls)
    {
        if (items is null)
        {
            throw Invalid(field);
        }

        if (items.Count > max)
        {
            throw Invalid($"{field} (too many)");
        }

        var list = new List<string>(items.Count);

        foreach (var item in items)
        {
            if (string.IsNullOrWhiteSpace(item))
            {
                throw Invalid(field);
            }

            var trimmed = item.Trim();

            if (urls && !IsAbsoluteHttpUrl(trimmed))
            {
                throw Invalid(field);
            }

            list.Add(trimmed);
        }

        return list.ToArray();
    }

    /// <summary>شكل بس (3-أ): مطلق http/https، حتى 2048، بدون مسافات. التطبيع مسؤولية rasid-ai (BD-26).</summary>
    private static bool IsAbsoluteHttpUrl(string value)
    {
        var url = value.Trim();

        if (url.Length == 0 || LocalizedText.CountCodePoints(url) > MaxUrlLength || url.Any(char.IsWhiteSpace))
        {
            return false;
        }

        return Uri.TryCreate(url, UriKind.Absolute, out var uri)
            && (uri.Scheme == Uri.UriSchemeHttp || uri.Scheme == Uri.UriSchemeHttps);
    }
}
