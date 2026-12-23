using FluentValidation;
using Microsoft.EntityFrameworkCore;
using Rasid.Application.Common;
using Rasid.Application.Common.Exceptions;
using Rasid.Application.DTOs.Reports;
using Rasid.Application.Interfaces;
using Rasid.Application.Localization;
using Rasid.Application.Options;
using Rasid.Application.Validators;
using Rasid.Domain.Entities;
using Rasid.Domain.Enums;

namespace Rasid.Application.Services;

/// <summary>
/// Report creation and the user's own list. Every saved text goes through the scrubber first.
/// Intentionally has no logger so report content is never written to logs (BD-84).
/// </summary>
public sealed class ReportService : IReportService
{
    private readonly IAppDbContext _db;
    private readonly ICurrentUser _currentUser;
    private readonly IClock _clock;
    private readonly IScrubber _scrubber;
    private readonly IValidator<CreateReportRequest> _createValidator;
    private readonly IValidator<PageQuery> _pageValidator;

    public ReportService(
        IAppDbContext db,
        ICurrentUser currentUser,
        IClock clock,
        IScrubber scrubber,
        IValidator<CreateReportRequest> createValidator,
        IValidator<PageQuery> pageValidator)
    {
        _db = db;
        _currentUser = currentUser;
        _clock = clock;
        _scrubber = scrubber;
        _createValidator = createValidator;
        _pageValidator = pageValidator;
    }

    public async Task<ReportCreatedDto> CreateAsync(CreateReportRequest request, CancellationToken cancellationToken = default)
    {
        _createValidator.EnsureValid(request);

        var userId = RequireUserId();

        var report = request.ScanId is { } scanId
            ? await FromScanAsync(userId, scanId, cancellationToken)
            : Report.Create(userId, null, Clean(request.Text!.Trim()), null, null, true, _clock.UtcNow);

        _db.Reports.Add(report);

        try
        {
            await _db.SaveChangesAsync(cancellationToken);
        }
        catch (DbUpdateException) when (request.ScanId.HasValue)
        {
            // Lost a race: the same report was sent twice, or the scan was deleted meanwhile.
            _db.ChangeTracker.Clear();

            if (await IsReportedAsync(userId, request.ScanId.Value, cancellationToken))
            {
                throw new ConflictException(Messages.Get(MessageKeys.Reports.Duplicate));
            }

            if (!await _db.Scans.AnyAsync(x => x.Id == request.ScanId.Value, cancellationToken))
            {
                throw new NotFoundException();
            }

            throw;
        }

        return new ReportCreatedDto(report.Id, report.Status, report.CreatedAt);
    }

    public async Task<PagedResult<ReportSummaryDto>> ListMineAsync(PageQuery query, CancellationToken cancellationToken = default)
    {
        _pageValidator.EnsureValid(query);

        var userId = RequireUserId();

        // Ingested reports have no UserId any more, so they drop out on their own.
        var mine = _db.Reports.AsNoTracking().Where(x => x.UserId == userId);

        var total = await mine.CountAsync(cancellationToken);

        var items = await mine
            .OrderByDescending(x => x.CreatedAt)
            .ThenByDescending(x => x.Id)
            .Skip((query.Page - 1) * query.PageSize)
            .Take(query.PageSize)
            .Select(x => new ReportSummaryDto(x.Id, x.Status, x.CreatedAt, x.ReviewedAt))
            .ToListAsync(cancellationToken);

        return new PagedResult<ReportSummaryDto>(items, query.Page, query.PageSize, total);
    }

    private async Task<Report> FromScanAsync(Guid userId, Guid scanId, CancellationToken cancellationToken)
    {
        var scan = await _db.Scans
            .AsNoTracking()
            .Include(x => x.Result)
            .Include(x => x.Evidence)
            .FirstOrDefaultAsync(x => x.Id == scanId && x.UserId == userId, cancellationToken)
            ?? throw new NotFoundException();

        if (scan.Status != ScanStatus.Completed)
        {
            throw new ConflictException(Messages.Get(MessageKeys.Reports.ScanNotCompleted));
        }

        if (await IsReportedAsync(userId, scanId, cancellationToken))
        {
            throw new ConflictException(Messages.Get(MessageKeys.Reports.Duplicate));
        }

        var result = scan.Result
            ?? throw new InvalidOperationException($"Completed scan '{scan.Id}' has no ScanResult.");

        var text = scan.InputType == InputType.Image ? result.OcrText : scan.Content;

        if (string.IsNullOrWhiteSpace(text))
        {
            throw new ConflictException(Messages.Get(MessageKeys.Reports.NoText));
        }

        var cleanedText = Clean(text);
        var snapshot = ReportSnapshot.Build(result, scan.Evidence, _scrubber)!;

        return Report.Create(userId, scanId, cleanedText, result.Category, snapshot.ToJson(), true, _clock.UtcNow);
    }

    private string Clean(string text) =>
        ScrubbedText.Limit(_scrubber.Scrub(text).Text, ScanOptions.DefaultTextMaxChars);

    private Task<bool> IsReportedAsync(Guid userId, Guid scanId, CancellationToken cancellationToken) =>
        _db.Reports.AnyAsync(x => x.UserId == userId && x.ScanId == scanId, cancellationToken);

    private Guid RequireUserId() =>
        _currentUser.UserId ?? throw new UnauthorizedException(Messages.Get(ErrorCodes.Unauthorized));
}
