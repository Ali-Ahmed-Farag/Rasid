using System.Text.Encodings.Web;
using System.Text.Json;
using System.Text.Json.Serialization;
using Rasid.Application.DTOs.Reports;
using Rasid.Application.DTOs.Scans;
using Rasid.Application.Interfaces;
using Rasid.Application.Localization;
using Rasid.Domain.Entities;
using Rasid.Domain.Enums;
using Rasid.Domain.ValueObjects;

namespace Rasid.Application.Services;

/// <summary>
/// The allow-listed copy of a scan result kept with a report (AD-28). Only the members below are
/// stored: phones, entities, OCR text and full links never get in.
/// </summary>
public sealed record ReportSnapshot(
    Verdict Verdict,
    Category? Category,
    decimal Confidence,
    IReadOnlyDictionary<string, string> Summary,
    IReadOnlyList<IReadOnlyDictionary<string, string>> Reasons,
    IReadOnlyList<SourceDto> Sources,
    IReadOnlyList<string> Claims,
    IReadOnlyList<string> Links,
    AgentsDto Agents)
{
    private static readonly JsonSerializerOptions JsonOptions = new()
    {
        PropertyNamingPolicy = JsonNamingPolicy.CamelCase,
        Encoder = JavaScriptEncoder.UnsafeRelaxedJsonEscaping,
        Converters = { new JsonStringEnumConverter() },
    };

    /// <summary>
    /// Returns null when there is no scan result (a direct text report). A scrub failure propagates,
    /// so the caller saves nothing.
    /// </summary>
    public static ReportSnapshot? Build(ScanResult? result, IEnumerable<Evidence> evidence, IScrubber scrubber)
    {
        if (result is null)
        {
            return null;
        }

        string Scrub(string text) => scrubber.Scrub(text).Text;

        IReadOnlyDictionary<string, string> ScrubEachLanguage(LocalizedText text) =>
            text.ToDictionary().ToDictionary(entry => entry.Key, entry => Scrub(entry.Value));

        return new ReportSnapshot(
            result.Verdict,
            result.Category,
            result.Confidence,
            ScrubEachLanguage(result.Summary),
            result.Reasons.Select(ScrubEachLanguage).ToArray(),
            evidence.OrderBy(item => item.Ordinal)
                .Select(item => new SourceDto(item.Type, item.Title, item.Url))
                .ToArray(),
            result.Extracted.Claims.Select(Scrub).ToArray(),
            ToHosts(result.Extracted.Links),
            AgentsDto.From(result.Agents));
    }

    public string ToJson() => JsonSerializer.Serialize(this, JsonOptions);

    public static ReportSnapshot FromJson(string json) =>
        JsonSerializer.Deserialize<ReportSnapshot>(json, JsonOptions)
        ?? throw new InvalidOperationException("Stored AnalysisSnapshotJson is null.");

    public AnalysisSnapshotDto ToDto(string? language) => new(
        Verdict,
        Category,
        Confidence,
        LocalizedText.Create(Summary).Resolve(language),
        Reasons.Select(reason => LocalizedText.Create(reason).Resolve(language)).ToArray(),
        Sources.Select(Localize).ToArray(),
        new SnapshotExtractedDto(Claims, Links),
        Agents);

    /// <summary>The system's own sources are titled in the request language, as in the scan result.</summary>
    private static SourceDto Localize(SourceDto source) => source.Type switch
    {
        SourceType.ModelAnalysis =>
            new SourceDto(source.Type, Messages.Get(MessageKeys.Scans.SourceModelAnalysis), source.Url),
        SourceType.UserReports =>
            new SourceDto(source.Type, Messages.Get(MessageKeys.Scans.SourceUserReports), source.Url),
        _ => source,
    };

    /// <summary>D16: the host only (punycode, lower case, no duplicates). Anything unreadable is dropped.</summary>
    private static string[] ToHosts(IEnumerable<string> links) =>
        links
            .Select(link => Uri.TryCreate(link, UriKind.Absolute, out var uri)
                && (uri.Scheme == Uri.UriSchemeHttp || uri.Scheme == Uri.UriSchemeHttps)
                    ? uri.IdnHost.ToLowerInvariant()
                    : string.Empty)
            .Where(host => host.Length > 0)
            .Distinct(StringComparer.Ordinal)
            .ToArray();
}
