using Rasid.Domain.Enums;

namespace Rasid.Application.DTOs.Scans;

public sealed record ScanResultDto(
    Guid Id,
    ScanStatus Status,
    InputType InputType,
    DateTime CreatedAt,
    Verdict? Verdict,
    Category? Category,
    decimal? Confidence,
    string? Summary,
    IReadOnlyList<string> Reasons,
    IReadOnlyList<SourceDto> Sources,
    ExtractedDto Extracted,
    AgentsDto Agents,
    ScanErrorDto? Error);