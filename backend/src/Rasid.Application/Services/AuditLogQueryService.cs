using FluentValidation;
using Microsoft.EntityFrameworkCore;
using Rasid.Application.Common;
using Rasid.Application.DTOs.Admin;
using Rasid.Application.Interfaces;
using Rasid.Application.Validators;

namespace Rasid.Application.Services;

public sealed class AuditLogQueryService : IAuditLogQueryService
{
    private readonly IAppDbContext _db;
    private readonly IValidator<AuditLogFilter> _filterValidator;
    private readonly IValidator<PageQuery> _pageValidator;

    public AuditLogQueryService(
        IAppDbContext db,
        IValidator<AuditLogFilter> filterValidator,
        IValidator<PageQuery> pageValidator)
    {
        _db = db;
        _filterValidator = filterValidator;
        _pageValidator = pageValidator;
    }

    public async Task<PagedResult<AuditLogItem>> ListAsync(
        AuditLogFilter filter,
        PageQuery query,
        CancellationToken cancellationToken = default)
    {
        _pageValidator.EnsureValid(query);
        _filterValidator.EnsureValid(filter);

        var logs = _db.AuditLogs.AsNoTracking();

        if (filter.Action is not null)
        {
            logs = logs.Where(x => x.Action == filter.Action);
        }

        if (filter.From is { } from)
        {
            var start = from.ToDateTime(TimeOnly.MinValue, DateTimeKind.Utc);
            logs = logs.Where(x => x.CreatedAt >= start);
        }

        // The last possible day has no next day, and nothing can be after it.
        if (filter.To is { } to && to < DateOnly.MaxValue)
        {
            var end = to.AddDays(1).ToDateTime(TimeOnly.MinValue, DateTimeKind.Utc);
            logs = logs.Where(x => x.CreatedAt < end);
        }

        var total = await logs.CountAsync(cancellationToken);

        var items = await logs
            .OrderByDescending(x => x.CreatedAt)
            .ThenBy(x => x.Id)
            .Skip((query.Page - 1) * query.PageSize)
            .Take(query.PageSize)
            .Select(x => new AuditLogItem(x.Id, x.ActorId, x.Action, x.TargetType, x.TargetId, x.CreatedAt))
            .ToListAsync(cancellationToken);

        return new PagedResult<AuditLogItem>(items, query.Page, query.PageSize, total);
    }
}
