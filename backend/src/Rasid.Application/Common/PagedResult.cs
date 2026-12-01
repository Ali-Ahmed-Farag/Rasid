namespace Rasid.Application.Common;

/// <summary>الرد الموحد للقوائم: { items, page, pageSize, total }.</summary>
public sealed record PagedResult<T>(
    IReadOnlyList<T> Items,
    int Page,
    int PageSize,
    int Total);