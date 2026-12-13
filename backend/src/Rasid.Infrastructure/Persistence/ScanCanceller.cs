using Microsoft.EntityFrameworkCore;
using Rasid.Application.Interfaces;
using Rasid.Domain.Enums;

namespace Rasid.Infrastructure.Persistence;

/// <summary>مفيش logger عمدًا (ما نسجلش أي محتوى).</summary>
public sealed class ScanCanceller : IScanCanceller
{
    private readonly AppDbContext _db;
    private readonly IClock _clock;
    private readonly ITempFileStore _tempFiles;

    public ScanCanceller(AppDbContext db, IClock clock, ITempFileStore tempFiles)
    {
        _db = db;
        _clock = clock;
        _tempFiles = tempFiles;
    }

    public async Task<CancelOutcome> TryCancelAsync(Guid scanId, Guid userId, CancellationToken cancellationToken = default)
    {
        var now = _clock.UtcNow;

        await using var transaction = await _db.Database.BeginTransactionAsync(cancellationToken);

        // المرجع بيتقرا قبل ما يتصفّر، عشان نمسح الملف بعد الـ commit.
        var fileRef = await _db.Scans
            .AsNoTracking()
            .Where(x => x.Id == scanId && x.UserId == userId)
            .Select(x => x.TempFileRef)
            .FirstOrDefaultAsync(cancellationToken);

        var updated = await _db.Scans
            .Where(x => x.Id == scanId
                && x.UserId == userId
                && (x.Status == ScanStatus.Pending || x.Status == ScanStatus.Processing))
            .ExecuteUpdateAsync(
                s => s.SetProperty(x => x.Status, ScanStatus.Cancelled)
                      .SetProperty(x => x.Content, (string?)null)
                      .SetProperty(x => x.TempFileRef, (string?)null),
                cancellationToken);

        if (updated > 0)
        {
            await _db.ScanJobs
                .Where(j => j.ScanId == scanId && (j.State == JobState.Queued || j.State == JobState.Running))
                .ExecuteUpdateAsync(
                    s => s.SetProperty(x => x.State, JobState.Cancelled)
                          .SetProperty(x => x.LeaseUntil, (DateTime?)null)
                          .SetProperty(x => x.WorkerId, (string?)null)
                          .SetProperty(x => x.TempFileRef, (string?)null)
                          .SetProperty(x => x.UpdatedAt, now),
                    cancellationToken);

            await transaction.CommitAsync(cancellationToken);

            if (fileRef is not null)
            {
                await _tempFiles.DeleteAsync(fileRef, CancellationToken.None);
            }

            return CancelOutcome.Cancelled;
        }

        var status = await _db.Scans
            .AsNoTracking()
            .Where(x => x.Id == scanId && x.UserId == userId)
            .Select(x => (ScanStatus?)x.Status)
            .FirstOrDefaultAsync(cancellationToken);

        await transaction.CommitAsync(cancellationToken);

        return status switch
        {
            null => CancelOutcome.NotFound,
            ScanStatus.Cancelled => CancelOutcome.AlreadyCancelled,
            _ => CancelOutcome.AlreadyFinished,
        };
    }
}
