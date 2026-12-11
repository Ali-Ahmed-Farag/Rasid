namespace Rasid.Application.DTOs.Ai;

/// <summary>طلب POST /v1/analyze/link. ممنوع أي scanId أو userId هنا.</summary>
public sealed record AiLinkRequest(string Url);