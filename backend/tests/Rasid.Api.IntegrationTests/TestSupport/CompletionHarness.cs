using Rasid.Application.DTOs.Ai;
using Rasid.Application.DTOs.Scans;
using Rasid.Application.Interfaces;
using Rasid.Domain.Enums;
using Rasid.Domain.ValueObjects;
using Rasid.Infrastructure.Persistence;

namespace Rasid.Api.IntegrationTests.TestSupport;

internal static class CompletionHarness
{
    public static ScanCompletionService CreateCompletion(AppDbContext context, ClaimerClock clock, ITempFileStore? files = null) =>
        new(context, clock, files ?? TestFiles.Store);

    public static ValidatedAiResult SampleResult(int sourcesCount = 2)
    {
        var sources = new List<SourceDto> { new(SourceType.ThreatFeed, "قائمة تصيّد", "https://example.org/feed") };

        while (sources.Count < sourcesCount)
        {
            sources.Add(new SourceDto(SourceType.ModelAnalysis, $"تحليل {sources.Count}", null));
        }

        return new ValidatedAiResult(
            Verdict.Dangerous,
            Category.Scam,
            0.93m,
            LocalizedText.Single("ar", "ملخص"),
            new[] { LocalizedText.Single("ar", "سبب") },
            sources,
            ExtractedData.Create(new[] { "claim" }, null, null, null),
            AgentStatuses.All(AgentStatus.Succeeded),
            null);
    }
}
