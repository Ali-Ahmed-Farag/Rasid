namespace Rasid.Application.Common;

/// <summary>Standard pagination query (BD-76): page >= 1, pageSize 1..50 (default 20).</summary>
public sealed record PageQuery(int Page = 1, int PageSize = PageQuery.DefaultPageSize)
{
    public const int DefaultPageSize = 20;

    public const int MaxPageSize = 50;
}