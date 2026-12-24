using FluentValidation;
using Microsoft.EntityFrameworkCore;
using Rasid.Application.Common.Exceptions;
using Rasid.Application.DTOs.Internal;
using Rasid.Application.Interfaces;
using Rasid.Application.Localization;
using Rasid.Application.Validators;
using Rasid.Domain.Entities;
using Rasid.Domain.Enums;

namespace Rasid.Application.Services;

/// <summary>
/// The data engineering side of a report: the FIFO queue of accepted reports and their outcome.
/// Intentionally has no logger so report content is never written to logs (BD-84).
/// </summary>
public sealed class InternalReportsService : IInternalReportsService
{
    public const int DefaultLimit = 100;
    public const int MaxLimit = 500;

    private readonly IAppDbContext _db;
    private readonly IValidator<ReportOutcomeRequest> _outcomeValidator;

    public InternalReportsService(IAppDbContext db, IValidator<ReportOutcomeRequest> outcomeValidator)
    {
        _db = db;
        _outcomeValidator = outcomeValidator;
    }

    public async Task<AcceptedReportsResult> GetAcceptedAsync(int limit, CancellationToken cancellationToken = default)
    {
        if (limit is < 1 or > MaxLimit)
        {
            throw new ValidationFailedException(
                "limit",
                Messages.Format(MessageKeys.Validation.LimitRange, MaxLimit));
        }

        var waiting = _db.Reports
            .AsNoTracking()
            .Where(x => x.Status == ReportStatus.Accepted && x.IngestionState == IngestionState.Pending);

        var total = await waiting.CountAsync(cancellationToken);

        var items = await waiting
            .OrderBy(x => x.ReviewedAt)
            .ThenBy(x => x.Id)
            .Take(limit)
            .Select(x => new AcceptedReportDto(x.Id, x.CleanedText!, x.Category!.Value))
            .ToListAsync(cancellationToken);

        // What is still waiting after this batch.
        return new AcceptedReportsResult(items, Math.Max(0, total - items.Count));
    }

    public async Task SetOutcomeAsync(
        Guid id,
        ReportOutcomeRequest request,
        CancellationToken cancellationToken = default)
    {
        _outcomeValidator.EnsureValid(request);

        try
        {
            await ApplyAsync(id, request, cancellationToken);
        }
        catch (DbUpdateConcurrencyException)
        {
            // The report changed meanwhile (same outcome twice, or deleted): decide again on the new state.
            _db.ChangeTracker.Clear();
            await ApplyAsync(id, request, cancellationToken);
        }
    }

    private async Task ApplyAsync(Guid id, ReportOutcomeRequest request, CancellationToken cancellationToken)
    {
        var report = await _db.Reports.FirstOrDefaultAsync(x => x.Id == id, cancellationToken);
        var discard = request.Outcome == ReportOutcome.Discarded;

        if (report is null)
        {
            if (discard)
            {
                return;
            }

            throw new NotFoundException();
        }

        if (!discard && report.IngestionState == IngestionState.Ingested)
        {
            if (string.Equals(report.DatasetVersion, request.DatasetVersion, StringComparison.Ordinal))
            {
                return;
            }

            throw Conflict();
        }

        if (report.Status != ReportStatus.Accepted || report.IngestionState != IngestionState.Pending)
        {
            throw Conflict();
        }

        if (discard)
        {
            _db.Reports.Remove(report);
        }
        else
        {
            report.MarkIngested(request.DatasetVersion!);
        }

        await _db.SaveChangesAsync(cancellationToken);
    }

    private static ConflictException Conflict() => new(Messages.Get(MessageKeys.Reports.OutcomeConflict));
}
