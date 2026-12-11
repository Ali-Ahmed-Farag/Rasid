namespace Rasid.Application.DTOs.Ai;

/// <summary>طلب POST /v1/analyze/text. ممنوع أي scanId أو userId هنا (قاعدة العقد).</summary>
public sealed record AiTextRequest(string Content);