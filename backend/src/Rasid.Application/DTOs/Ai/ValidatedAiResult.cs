using Rasid.Application.DTOs.Scans;
using Rasid.Domain.Enums;
using Rasid.Domain.ValueObjects;

namespace Rasid.Application.DTOs.Ai;

/// <summary>رد الـ AI بعد التحقق وتحويله لأنواع الـ Domain. جاهز لـ ScanResult.Create وEvidence.</summary>
public sealed record ValidatedAiResult(
    Verdict Verdict,
    Category? Category,
    decimal Confidence,
    LocalizedText Summary,
    IReadOnlyList<LocalizedText> Reasons,
    IReadOnlyList<SourceDto> Sources,
    ExtractedData Extracted,
    AgentStatuses Agents,
    string? OcrText);