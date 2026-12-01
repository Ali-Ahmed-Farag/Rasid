namespace Rasid.Application.Common;

/// <summary>جسم الخطأ الموحد: { code, message, details?, traceId? }.</summary>
public sealed record ApiError(
    string Code,
    string Message,
    IReadOnlyList<ApiErrorDetail>? Details = null,
    string? TraceId = null);

public sealed record ApiErrorDetail(string Field, string Message);