using Rasid.Application.DTOs.Scans;
using Rasid.Domain.Enums;

namespace Rasid.Application.DTOs.Reports;

/// <summary>The stored snapshot resolved to the request language.</summary>
public sealed record AnalysisSnapshotDto(
    Verdict Verdict,
    Category? Category,
    decimal Confidence,
    string Summary,
    IReadOnlyList<string> Reasons,
    IReadOnlyList<SourceDto> Sources,
    SnapshotExtractedDto Extracted,
    AgentsDto Agents);

public sealed record SnapshotExtractedDto(IReadOnlyList<string> Claims, IReadOnlyList<string> Links);
