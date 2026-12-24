using System.Globalization;
using FluentValidation;
using Microsoft.EntityFrameworkCore;
using Rasid.Application.Common;
using Rasid.Application.Common.Exceptions;
using Rasid.Application.DTOs.Reports;
using Rasid.Application.Interfaces;
using Rasid.Application.Localization;
using Rasid.Application.Validators;
using Rasid.Domain.Entities;
using Rasid.Domain.Enums;

namespace Rasid.Application.Services;

/// <summary>
/// Reviewer queue and decisions.
/// Intentionally has no logger so report content is never written to logs (BD-84).
/// </summary>
public sealed class ReportReviewService : IReportReviewService
{
    private readonly IAppDbContext _db;
    private readonly ICurrentUser _currentUser;
    private readonly IClock _clock;
    private readonly IScrubber _scrubber;
    private readonly IAuditLogger _audit;
    private readonly IValidator<ReviewReportRequest> _reviewValidator;
    private readonly IValidator<PageQuery> _pageValidator;

    public ReportReviewService(
        IAppDbContext db,
        ICurrentUser currentUser,
        IClock clock,
        IScrubber scrubber,
        IAuditLogger audit,
        IValidator<ReviewReportRequest> reviewValidator,
        IValidator<PageQuery> pageValidator)
    {
        _db = db;
        _currentUser = currentUser;
        _clock = clock;
        _scrubber = scrubber;
        _audit = audit;
        _reviewValidator = reviewValidator;
        _pageValidator = pageValidator;
    }

    public async Task<PagedResult<AdminReportSummaryDto>> ListAsync(
        ReportStatus? status,
        PageQuery query,
        CancellationToken cancellationToken = default)
    {
        _pageValidator.EnsureValid(query);

        var wanted = status ?? ReportStatus.PendingReview;

        // Model binding accepts any number, so undefined values are rejected here.
        if (!Enum.IsDefined(wanted))
        {
            throw new ValidationFailedException("status", Messages.Get(MessageKeys.Validation.InvalidValue));
        }

        var reports = _db.Reports.AsNoTracking().Where(x => x.Status == wanted);

        var total = await reports.CountAsync(cancellationToken);

        var items = await reports
            .OrderBy(x => x.CreatedAt)
            .ThenBy(x => x.Id)
            .Skip((query.Page - 1) * query.PageSize)
            .Take(query.PageSize)
            .Select(x => new AdminReportSummaryDto(x.Id, x.Status, x.CreatedAt))
            .ToListAsync(cancellationToken);

        return new PagedResult<AdminReportSummaryDto>(items, query.Page, query.PageSize, total);
    }

    public async Task<AdminReportDetailDto> GetAsync(Guid id, CancellationToken cancellationToken = default)
    {
        var report = await _db.Reports.AsNoTracking().FirstOrDefaultAsync(x => x.Id == id, cancellationToken)
            ?? throw new NotFoundException();

        var decision = await _db.ReviewDecisions
            .AsNoTracking()
            .Where(x => x.ReportId == id)
            .Select(x => (ReviewAction?)x.Decision)
            .FirstOrDefaultAsync(cancellationToken);

        return ToDetail(report, decision);
    }

    public async Task<AdminReportDetailDto> ReviewAsync(
        Guid id,
        ReviewReportRequest request,
        CancellationToken cancellationToken = default)
    {
        _reviewValidator.EnsureValid(request);

        var reviewerId = _currentUser.UserId
            ?? throw new UnauthorizedException(Messages.Get(ErrorCodes.Unauthorized));

        var report = await _db.Reports.FirstOrDefaultAsync(x => x.Id == id, cancellationToken)
            ?? throw new NotFoundException();

        if (report.Status != ReportStatus.PendingReview)
        {
            throw AlreadyReviewed();
        }

        var action = request.Decision!.Value;
        var decision = action == ReviewAction.Accept
            ? Accept(report, reviewerId, request)
            : report.Reject(reviewerId, _clock.UtcNow);

        _db.ReviewDecisions.Add(decision);

        try
        {
            // One SaveChanges: the report, the decision and the audit row are saved together or not at all.
            await _audit.LogAsync(
                reviewerId,
                AuditActions.ReportReview,
                nameof(Report),
                report.Id.ToString(),
                cancellationToken);
        }
        catch (DbUpdateConcurrencyException)
        {
            _db.ChangeTracker.Clear();

            throw AlreadyReviewed();
        }

        return ToDetail(report, action);
    }

    private ReviewDecision Accept(Report report, Guid reviewerId, ReviewReportRequest request)
    {
        if (request.Category is null && report.Category is null)
        {
            throw new ValidationFailedException(
                "category",
                Messages.Get(MessageKeys.Validation.ReviewCategoryRequired));
        }

        return report.Accept(reviewerId, request.Category, CleanNote(request.Note), _clock.UtcNow);
    }

    private string? CleanNote(string? note) =>
        string.IsNullOrWhiteSpace(note)
            ? null
            : ScrubbedText.LimitUtf16(_scrubber.Scrub(note.Trim()).Text, Report.MaxReviewNoteLength);

    private static ConflictException AlreadyReviewed() =>
        new(Messages.Get(MessageKeys.Reports.AlreadyReviewed));

    private static AdminReportDetailDto ToDetail(Report report, ReviewAction? decision) => new(
        report.Id,
        report.Status,
        report.CleanedText,
        report.AnalysisSnapshotJson is { } json
            ? ReportSnapshot.FromJson(json).ToDto(CultureInfo.CurrentUICulture.Name)
            : null,
        report.Category,
        report.ConsentGiven,
        decision,
        report.ReviewNote,
        report.CreatedAt,
        report.ReviewedAt);
}
