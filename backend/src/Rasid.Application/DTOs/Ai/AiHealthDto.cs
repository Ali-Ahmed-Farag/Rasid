namespace Rasid.Application.DTOs.Ai;

/// <summary>رد GET /v1/health. للوج والمراقبة بس. الحقول الفعلية تتأكد لما DS يسلّم الـ openapi.</summary>
public sealed record AiHealthDto(string? Status, string? ActiveModel);