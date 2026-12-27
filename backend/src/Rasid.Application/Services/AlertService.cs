using FluentValidation;
using Microsoft.EntityFrameworkCore;
using Rasid.Application.Common;
using Rasid.Application.Common.Exceptions;
using Rasid.Application.DTOs.Alerts;
using Rasid.Application.Interfaces;
using Rasid.Application.Validators;
using Rasid.Domain.Entities;

namespace Rasid.Application.Services;

public sealed class AlertService : IAlertService
{
    private readonly IAppDbContext _db;
    private readonly ICurrentUser _currentUser;
    private readonly IClock _clock;
    private readonly IAuditLogger _audit;
    private readonly IValidator<CreateAlertRequest> _createValidator;
    private readonly IValidator<PageQuery> _pageValidator;

    public AlertService(
        IAppDbContext db,
        ICurrentUser currentUser,
        IClock clock,
        IAuditLogger audit,
        IValidator<CreateAlertRequest> createValidator,
        IValidator<PageQuery> pageValidator)
    {
        _db = db;
        _currentUser = currentUser;
        _clock = clock;
        _audit = audit;
        _createValidator = createValidator;
        _pageValidator = pageValidator;
    }

    public async Task<PagedResult<AlertSummaryDto>> ListActiveAsync(
        PageQuery query,
        CancellationToken cancellationToken = default)
    {
        _pageValidator.EnsureValid(query);

        var now = _clock.UtcNow;
        var active = _db.Alerts
            .AsNoTracking()
            .Where(x => x.StartsAt <= now && (x.EndsAt == null || x.EndsAt > now));

        var total = await active.CountAsync(cancellationToken);

        var alerts = await active
            .OrderByDescending(x => x.StartsAt)
            .ThenBy(x => x.Id)
            .Skip(query.Offset)
            .Take(query.PageSize)
            .ToListAsync(cancellationToken);

        var items = alerts
            .Select(x => new AlertSummaryDto(
                x.Id, x.Title, x.Description, Utc(x.StartsAt), Utc(x.EndsAt), Utc(x.CreatedAt)))
            .ToArray();

        return new PagedResult<AlertSummaryDto>(items, query.Page, query.PageSize, total);
    }

    public async Task<AlertDetailDto> GetAsync(Guid id, CancellationToken cancellationToken = default)
    {
        var now = _clock.UtcNow;

        // A scheduled alert stays hidden until it starts. An ended one can still be opened.
        var alert = await _db.Alerts
            .AsNoTracking()
            .FirstOrDefaultAsync(x => x.Id == id && x.StartsAt <= now, cancellationToken)
            ?? throw new NotFoundException();

        return Detail(alert);
    }

    public async Task<AlertDetailDto> CreateAsync(
        CreateAlertRequest request,
        CancellationToken cancellationToken = default)
    {
        var actorId = _currentUser.UserId ?? throw new ForbiddenException();
        _createValidator.EnsureValid(request);

        var now = _clock.UtcNow;
        var alert = Alert.Create(
            request.Title!.Trim(),
            request.Description!.Trim(),
            request.StartsAt?.ToUniversalTime() ?? now,
            request.EndsAt?.ToUniversalTime(),
            actorId,
            now);
        _db.Alerts.Add(alert);

        // Saves the alert and the audit row together.
        await _audit.LogAsync(
            actorId, AuditActions.AlertCreate, nameof(Alert), alert.Id.ToString(), cancellationToken);

        return Detail(alert);
    }

    public async Task DeleteAsync(Guid id, CancellationToken cancellationToken = default)
    {
        var actorId = _currentUser.UserId ?? throw new ForbiddenException();
        var alert = await _db.Alerts.FirstOrDefaultAsync(x => x.Id == id, cancellationToken)
            ?? throw new NotFoundException();

        alert.Delete(_clock.UtcNow);

        try
        {
            await _audit.LogAsync(
                actorId, AuditActions.AlertDelete, nameof(Alert), alert.Id.ToString(), cancellationToken);
        }
        catch (DbUpdateConcurrencyException)
        {
            // Someone else deleted it first.
            _db.ChangeTracker.Clear();
            throw new NotFoundException();
        }
    }

    private static AlertDetailDto Detail(Alert x) =>
        new(x.Id, x.Title, x.Description, Utc(x.StartsAt), Utc(x.EndsAt), Utc(x.CreatedAt));

    // SQL Server drops the kind. Without it the JSON has no "Z" and clients read local time.
    private static DateTime Utc(DateTime value) => DateTime.SpecifyKind(value, DateTimeKind.Utc);

    private static DateTime? Utc(DateTime? value) => value is { } date ? Utc(date) : null;
}
