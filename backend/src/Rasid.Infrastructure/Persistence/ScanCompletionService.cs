using Microsoft.EntityFrameworkCore;
using Rasid.Application.DTOs.Ai;
using Rasid.Application.Interfaces;
using Rasid.Domain.Entities;
using Rasid.Domain.Enums;

namespace Rasid.Infrastructure.Persistence;

/// <summary>
/// معاملة الإكمال (BD-50): نتيجة + أدلة + Ledger + fact اتجاهات في معاملة واحدة. الخطوة الأولى UPDATE شرطي ذري:
/// الفحص لسه Processing والـ Job لسه Running بنفس الـ WorkerId. لو صفر صفوف: مفيش كتابة.
/// مفيش logger عمدًا (ما نسجلش أي محتوى).
/// </summary>
public sealed class ScanCompletionService : IScanCompletionService
{
    private readonly AppDbContext _db;
    private readonly IClock _clock;
    private readonly ITempFileStore _tempFiles;

    private readonly IDedupKeyService _dedupKeys;
    private readonly IDomainExtractor _domains;

    public ScanCompletionService(
        AppDbContext db,
        IClock clock,
        ITempFileStore tempFiles,
        IDedupKeyService dedupKeys,
        IDomainExtractor domains)
    {
        _db = db;
        _clock = clock;
        _tempFiles = tempFiles;
        _dedupKeys = dedupKeys;
        _domains = domains;
    }

    public async Task<bool> CompleteAsync(Guid scanId, string workerId, ValidatedAiResult result, CancellationToken cancellationToken = default)
    {
        ArgumentNullException.ThrowIfNull(result);
        ArgumentException.ThrowIfNullOrWhiteSpace(workerId);

        var now = _clock.UtcNow;

        await using var transaction = await _db.BeginTransactionAsync(cancellationToken);

        var scan = await _db.Scans
            .AsNoTracking()
            .Where(x => x.Id == scanId)
            .Select(x => new { x.InputType, x.Content, x.TempFileRef })
            .FirstOrDefaultAsync(cancellationToken);

        var updated = await _db.Scans
            .Where(x => x.Id == scanId
                && x.Status == ScanStatus.Processing
                && _db.ScanJobs.Any(j => j.ScanId == x.Id && j.WorkerId == workerId && j.State == JobState.Running))
            .ExecuteUpdateAsync(
                s => s.SetProperty(x => x.Status, ScanStatus.Completed)
                      .SetProperty(x => x.CompletedAt, (DateTime?)now)
                      .SetProperty(x => x.TempFileRef, (string?)null),
                cancellationToken);

        if (scan is null || updated == 0)
        {
            await transaction.RollbackAsync(cancellationToken);
            return false;
        }

        // Already counted under any retained key version: write nothing.
        foreach (var key in _dedupKeys.ComputeAll(scanId))
        {
            if (await _db.TrendIngestionLedger.AnyAsync(
                x => x.KeyVersion == key.KeyVersion && x.DedupKey == key.Hash,
                cancellationToken))
            {
                await transaction.RollbackAsync(cancellationToken);
                return false;
            }
        }

        _db.ScanResults.Add(ScanResult.Create(
            scanId,
            result.Verdict,
            result.Category,
            result.Confidence,
            result.Summary,
            result.Reasons,
            result.Extracted,
            result.Agents,
            result.OcrText));

        var ordinal = 0;

        foreach (var source in result.Sources)
        {
            _db.Evidence.Add(Evidence.Create(scanId, source.Type, source.Title, source.Url, ordinal++));
        }

        var current = _dedupKeys.Compute(scanId);
        _db.TrendIngestionLedger.Add(TrendIngestionLedger.Create(current.KeyVersion, current.Hash, now));

        // D36: a link scan uses its own link only; other scans use the first extracted link.
        var link = scan.InputType == InputType.Link ? scan.Content : result.Extracted?.Links.FirstOrDefault();

        _db.ScanTrendFacts.Add(ScanTrendFact.Create(
            now,
            result.Category,
            result.Verdict,
            _domains.ExtractRegistrableDomain(link)));

        await _db.SaveChangesAsync(cancellationToken);

        await _db.ScanJobs
            .Where(j => j.ScanId == scanId && j.WorkerId == workerId && j.State == JobState.Running)
            .ExecuteUpdateAsync(
                s => s.SetProperty(x => x.State, JobState.Completed)
                      .SetProperty(x => x.LeaseUntil, (DateTime?)null)
                      .SetProperty(x => x.WorkerId, (string?)null)
                      .SetProperty(x => x.TempFileRef, (string?)null)
                      .SetProperty(x => x.UpdatedAt, now),
                cancellationToken);

        await transaction.CommitAsync(cancellationToken);
        await DeleteTempFileAsync(scan.TempFileRef);

        return true;
    }

    public async Task<bool> FailAsync(Guid scanId, string workerId, string errorCode, CancellationToken cancellationToken = default)
    {
        ArgumentException.ThrowIfNullOrWhiteSpace(workerId);

        if (string.IsNullOrWhiteSpace(errorCode) || errorCode.Length > Scan.MaxErrorCodeLength)
        {
            throw new ArgumentException($"Error code is required and at most {Scan.MaxErrorCodeLength} characters.", nameof(errorCode));
        }

        var now = _clock.UtcNow;

        await using var transaction = await _db.BeginTransactionAsync(cancellationToken);

        var fileRef = await ReadTempFileRefAsync(scanId, cancellationToken);

        var updated = await _db.Scans
            .Where(x => x.Id == scanId
                && x.Status == ScanStatus.Processing
                && _db.ScanJobs.Any(j => j.ScanId == x.Id && j.WorkerId == workerId && j.State == JobState.Running))
            .ExecuteUpdateAsync(
                s => s.SetProperty(x => x.Status, ScanStatus.Failed)
                      .SetProperty(x => x.ErrorCode, (string?)errorCode)
                      .SetProperty(x => x.Content, (string?)null)
                      .SetProperty(x => x.TempFileRef, (string?)null),
                cancellationToken);

        if (updated == 0)
        {
            await transaction.RollbackAsync(cancellationToken);
            return false;
        }

        await _db.ScanJobs
            .Where(j => j.ScanId == scanId && j.WorkerId == workerId && j.State == JobState.Running)
            .ExecuteUpdateAsync(
                s => s.SetProperty(x => x.State, JobState.Failed)
                      .SetProperty(x => x.LastErrorCode, (string?)errorCode)
                      .SetProperty(x => x.LeaseUntil, (DateTime?)null)
                      .SetProperty(x => x.WorkerId, (string?)null)
                      .SetProperty(x => x.TempFileRef, (string?)null)
                      .SetProperty(x => x.UpdatedAt, now),
                cancellationToken);

        await transaction.CommitAsync(cancellationToken);
        await DeleteTempFileAsync(fileRef);

        return true;
    }

    private Task<string?> ReadTempFileRefAsync(Guid scanId, CancellationToken cancellationToken) =>
        _db.Scans
            .AsNoTracking()
            .Where(x => x.Id == scanId)
            .Select(x => x.TempFileRef)
            .FirstOrDefaultAsync(cancellationToken);

    // بعد الـ commit بس، ومن غير token: التنظيف لازم يكمل (فشل المسح شغل الـ scavenger).
    private Task DeleteTempFileAsync(string? fileRef) =>
        fileRef is null ? Task.CompletedTask : _tempFiles.DeleteAsync(fileRef, CancellationToken.None);
}
