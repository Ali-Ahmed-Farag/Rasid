using System.Text.Json;

namespace Rasid.Application.DTOs.Ai;

/// <summary>
/// رد rasid-ai الخام زي ما وصل (قبل التحقق). الـ enums نصوص عشان القيمة الغلط تتمسك في
/// AiResultValidator كـ internal_error بدل ما تطلع JsonException. الملخص والأسباب JsonElement
/// عشان نقبل نص عادي أو { ar, en } (CHG-10).
/// </summary>
public sealed record AiAnalysisResult(
    string? Verdict,
    string? Category,
    decimal? Confidence,
    JsonElement? Summary,
    IReadOnlyList<JsonElement>? Reasons,
    IReadOnlyList<AiSourceDto?>? Sources,
    AiExtractedDto? Extracted,
    AiAgentsDto? Agents,
    string? OcrText);

public sealed record AiSourceDto(string? Type, string? Title, string? Url);

public sealed record AiExtractedDto(
    IReadOnlyList<string?>? Claims,
    IReadOnlyList<string?>? Links,
    IReadOnlyList<string?>? Phones,
    IReadOnlyList<string?>? Entities);

public sealed record AiAgentsDto(
    string? MessageAnalyzer,
    string? LinkChecker,
    string? FactResearcher,
    string? VerdictWriter);