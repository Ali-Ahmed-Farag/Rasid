using System.Globalization;
using FluentValidation;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Options;
using Rasid.Application.Common;
using Rasid.Application.Common.Exceptions;
using Rasid.Application.DTOs.Images;
using Rasid.Application.DTOs.Scans;
using Rasid.Application.Interfaces;
using Rasid.Application.Localization;
using Rasid.Application.Options;
using Rasid.Application.Validators;
using Rasid.Domain.Entities;
using Rasid.Domain.Enums;
using Rasid.Domain.ValueObjects;

namespace Rasid.Application.Services;

/// <summary>
/// Scan creation (text/link/image), retrieval, listing, cancellation, and deletion.
/// Intentionally has no logger so scan content is never written to logs (BD-84).
/// </summary>
public sealed class ScanService : IScanService
{
    private readonly IAppDbContext _db;
    private readonly ICurrentUser _currentUser;
    private readonly IClock _clock;
    private readonly IScanCanceller _canceller;
    private readonly ScanOptions _options;
    private readonly IValidator<CreateScanRequest> _createValidator;
    private readonly IValidator<PageQuery> _pageValidator;
    private readonly IImageInspector _imageInspector;
    private readonly ITempFileStore _tempFiles;

    public ScanService(
        IAppDbContext db,
        ICurrentUser currentUser,
        IClock clock,
        IScanCanceller canceller,
        IOptions<ScanOptions> options,
        IValidator<CreateScanRequest> createValidator,
        IValidator<PageQuery> pageValidator,
        IImageInspector imageInspector,
        ITempFileStore tempFiles)
    {
        _db = db;
        _currentUser = currentUser;
        _clock = clock;
        _canceller = canceller;
        _options = options.Value;
        _createValidator = createValidator;
        _pageValidator = pageValidator;
        _imageInspector = imageInspector;
        _tempFiles = tempFiles;
    }

    public async Task<ScanAcceptedDto> CreateAsync(CreateScanRequest request, CancellationToken cancellationToken = default)
    {
        _createValidator.EnsureValid(request);

        var userId = RequireUserId();
        var now = _clock.UtcNow;
        var deadline = now.AddSeconds(_options.DeadlineTextSeconds);
        var content = request.InputType == InputType.Link ? request.Content.Trim() : request.Content;

        var scan = Scan.Create(userId, request.InputType, content, null, now, deadline);
        var job = ScanJob.Create(scan.Id, null, now);

        await using var transaction = await _db.BeginTransactionAsync(cancellationToken);

        _db.Scans.Add(scan);
        _db.ScanJobs.Add(job);

        await _db.SaveChangesAsync(cancellationToken);
        await transaction.CommitAsync(cancellationToken);

        return new ScanAcceptedDto(scan.Id, scan.Status, scan.InputType, scan.CreatedAt);
    }

    public async Task<ScanAcceptedDto> CreateImageAsync(ImageUpload upload, CancellationToken cancellationToken = default)
    {
        ArgumentNullException.ThrowIfNull(upload);

        var userId = RequireUserId();
        var start = upload.Content.Position;

        var inspection = await _imageInspector.InspectAsync(
            upload.Content,
            upload.Length,
            upload.ContentType,
            upload.FileName,
            cancellationToken);

        if (!inspection.IsValid)
        {
            var code = inspection.ErrorCode ?? ErrorCodes.InternalError;
            throw new AppException(code, Messages.Get(code));
        }

        // الفحص قرا الـ header بس، فنرجع لأول الملف قبل الحفظ.
        upload.Content.Position = start;

        var fileRef = await _tempFiles.SaveAsync(upload.Content, cancellationToken);

        try
        {
            var now = _clock.UtcNow;
            var scan = Scan.Create(userId, InputType.Image, null, fileRef, now, now.AddSeconds(_options.DeadlineImageSeconds));
            var job = ScanJob.Create(scan.Id, fileRef, now);

            await using var transaction = await _db.BeginTransactionAsync(cancellationToken);

            _db.Scans.Add(scan);
            _db.ScanJobs.Add(job);

            await _db.SaveChangesAsync(cancellationToken);
            await transaction.CommitAsync(cancellationToken);

            return new ScanAcceptedDto(scan.Id, scan.Status, scan.InputType, scan.CreatedAt);
        }
        catch
        {
            await _tempFiles.DeleteAsync(fileRef, CancellationToken.None);
            throw;
        }
    }

    public async Task<ScanResultDto> GetAsync(Guid id, CancellationToken cancellationToken = default)
    {
        var userId = RequireUserId();

        var scan = await _db.Scans
            .AsNoTracking()
            .Include(x => x.Result)
            .Include(x => x.Evidence)
            .FirstOrDefaultAsync(x => x.Id == id && x.UserId == userId, cancellationToken);

        if (scan is null)
        {
            throw new NotFoundException();
        }

        return ToResultDto(scan);
    }

    public async Task<PagedResult<ScanSummaryDto>> ListAsync(PageQuery query, CancellationToken cancellationToken = default)
    {
        _pageValidator.EnsureValid(query);

        var userId = RequireUserId();

        var baseQuery = _db.Scans
            .AsNoTracking()
            .Where(x => x.UserId == userId && x.Status != ScanStatus.Cancelled);

        var total = await baseQuery.CountAsync(cancellationToken);

        var items = await baseQuery
            .OrderByDescending(x => x.CreatedAt)
            .ThenByDescending(x => x.Id)
            .Skip((query.Page - 1) * query.PageSize)
            .Take(query.PageSize)
            .Select(x => new ScanSummaryDto(
                x.Id,
                x.Status,
                x.InputType,
                x.Result != null ? x.Result.Verdict : null,
                x.Result != null ? x.Result.Category : null,
                x.CreatedAt))
            .ToListAsync(cancellationToken);

        return new PagedResult<ScanSummaryDto>(items, query.Page, query.PageSize, total);
    }

    public async Task DeleteAsync(Guid id, CancellationToken cancellationToken = default)
    {
        var userId = RequireUserId();

        await using var transaction = await _db.BeginTransactionAsync(cancellationToken);

        var scan = await _db.Scans
            .Include(x => x.Job)
            .FirstOrDefaultAsync(x => x.Id == id && x.UserId == userId, cancellationToken);

        if (scan is null)
        {
            throw new NotFoundException();
        }

        var fileRef = scan.TempFileRef;

        // Cancel the job first, then remove the scan (cascade deletes Result, Evidence, and Job).
        scan.Job?.Cancel(_clock.UtcNow);
        _db.Scans.Remove(scan);

        await _db.SaveChangesAsync(cancellationToken);
        await transaction.CommitAsync(cancellationToken);

        if (fileRef is not null)
        {
            await _tempFiles.DeleteAsync(fileRef, CancellationToken.None);
        }
    }

    public async Task<ScanResultDto> CancelAsync(Guid id, CancellationToken cancellationToken = default)
    {
        var userId = RequireUserId();

        var outcome = await _canceller.TryCancelAsync(id, userId, cancellationToken);

        if (outcome == CancelOutcome.NotFound)
        {
            throw new NotFoundException();
        }

        if (outcome == CancelOutcome.AlreadyFinished)
        {
            throw new ConflictException(Messages.Get(MessageKeys.Scans.AlreadyFinished));
        }

        var scan = await _db.Scans
            .AsNoTracking()
            .FirstOrDefaultAsync(x => x.Id == id && x.UserId == userId, cancellationToken)
            ?? throw new NotFoundException();

        return ToResultDto(scan);
    }

    private Guid RequireUserId() =>
        _currentUser.UserId ?? throw new UnauthorizedException(Messages.Get(ErrorCodes.Unauthorized));

    private static ScanResultDto ToResultDto(Scan scan)
    {
        return scan.Status switch
        {
            ScanStatus.Pending => EmptyResult(scan, AgentStatuses.AllPending, error: null),
            ScanStatus.Processing => EmptyResult(scan, AgentStatuses.AllRunning, error: null),
            ScanStatus.Cancelled => EmptyResult(scan, AgentStatuses.AllPending, error: null),
            ScanStatus.Failed => EmptyResult(scan, AgentStatuses.AllPending, BuildError(scan.ErrorCode)),
            ScanStatus.Completed => CompletedResult(scan),
            _ => EmptyResult(scan, AgentStatuses.AllPending, error: null),
        };
    }

    private static ScanResultDto EmptyResult(Scan scan, AgentStatuses agents, ScanErrorDto? error) =>
        new(
            scan.Id,
            scan.Status,
            scan.InputType,
            scan.CreatedAt,
            Verdict: null,
            Category: null,
            Confidence: null,
            Summary: null,
            Reasons: Array.Empty<string>(),
            Sources: Array.Empty<SourceDto>(),
            Extracted: ExtractedDto.Empty,
            Agents: AgentsDto.From(agents),
            Error: error);

    private static ScanResultDto CompletedResult(Scan scan)
    {
        var result = scan.Result
            ?? throw new InvalidOperationException($"Completed scan '{scan.Id}' has no ScanResult.");

        var language = CultureInfo.CurrentUICulture.Name;

        var summary = result.Summary.Resolve(language);
        var reasons = result.Reasons.Select(r => r.Resolve(language)).ToArray();
        var sources = scan.Evidence
            .OrderBy(e => e.Ordinal)
            .Select(e => new SourceDto(e.Type, ResolveSourceTitle(e), e.Url))
            .ToArray();

        var extracted = new ExtractedDto(
            result.Extracted.Claims,
            result.Extracted.Links,
            result.Extracted.Phones,
            result.Extracted.Entities);

        return new ScanResultDto(
            scan.Id,
            scan.Status,
            scan.InputType,
            scan.CreatedAt,
            result.Verdict,
            result.Category,
            result.Confidence,
            summary,
            reasons,
            sources,
            extracted,
            AgentsDto.From(result.Agents),
            Error: null);
    }

    private static string ResolveSourceTitle(Evidence evidence) => evidence.Type switch
    {
        SourceType.ModelAnalysis => Messages.Get(MessageKeys.Scans.SourceModelAnalysis),
        SourceType.UserReports => Messages.Get(MessageKeys.Scans.SourceUserReports),
        _ => evidence.Title,
    };

    private static ScanErrorDto BuildError(string? errorCode)
    {
        var code = string.IsNullOrWhiteSpace(errorCode) ? ErrorCodes.InternalError : errorCode;
        return new ScanErrorDto(code, Messages.Get(MessageKeys.ForCode(code)));
    }
}
