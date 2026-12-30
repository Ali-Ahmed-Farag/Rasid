using Microsoft.EntityFrameworkCore;
using Rasid.Application.Interfaces;

namespace Rasid.Application.Services;

/// <summary>No logger, so push tokens are never written to logs.</summary>
public sealed class AlertPushService : IAlertPushService
{
    public const int BatchSize = 500;

    /// <summary>An alert that started longer ago than this is too old to announce.</summary>
    public static readonly TimeSpan MaxDelay = TimeSpan.FromHours(24);

    private readonly IAppDbContext _db;
    private readonly IClock _clock;
    private readonly IPushSender _sender;

    public AlertPushService(IAppDbContext db, IClock clock, IPushSender sender)
    {
        _db = db;
        _clock = clock;
        _sender = sender;
    }

    public async Task<PushRunResult> PublishDueAsync(CancellationToken cancellationToken = default)
    {
        var total = new PushRunResult(0, 0, 0, 0);

        if (!_sender.IsEnabled)
        {
            return total;
        }

        var now = _clock.UtcNow;
        var due = await _db.Alerts
            .AsNoTracking()
            .Where(x => x.PushSentAt == null && x.StartsAt <= now)
            .OrderBy(x => x.StartsAt)
            .Select(x => x.Id)
            .ToListAsync(cancellationToken);

        foreach (var id in due)
        {
            _db.ChangeTracker.Clear();

            var alert = await _db.Alerts
                .FirstOrDefaultAsync(x => x.Id == id && x.PushSentAt == null, cancellationToken);

            if (alert is null)
            {
                continue;
            }

            // Reserved before sending: a crash loses the push rather than repeating it (D50).
            alert.MarkPushHandled(now);

            try
            {
                await _db.SaveChangesAsync(cancellationToken);
            }
            catch (DbUpdateConcurrencyException)
            {
                // Deleted or taken by another run meanwhile.
                continue;
            }

            // Ended (D49) or too old: marked as handled and not sent.
            if (alert.EndsAt <= now || alert.StartsAt < now - MaxDelay)
            {
                continue;
            }

            total = await SendAsync(alert.Id, alert.Title, total, cancellationToken);
        }

        return total;
    }

    private async Task<PushRunResult> SendAsync(
        Guid alertId,
        string title,
        PushRunResult total,
        CancellationToken cancellationToken)
    {
        var tokens = await _db.Devices
            .AsNoTracking()
            .Select(x => x.Token)
            .ToListAsync(cancellationToken);

        foreach (var batch in tokens.Chunk(BatchSize))
        {
            PushResult result;

            try
            {
                result = await _sender.SendAlertAsync(alertId, title, batch, cancellationToken);
            }
            catch (Exception) when (!cancellationToken.IsCancellationRequested)
            {
                total = total with
                {
                    Failed = total.Failed + batch.Length,
                    FailedBatches = total.FailedBatches + 1,
                };
                continue;
            }

            total = total with
            {
                Sent = total.Sent + result.Sent,
                Failed = total.Failed + result.Failed,
                Removed = total.Removed + await RemoveAsync(result.InvalidTokens, cancellationToken),
            };
        }

        return total;
    }

    private async Task<int> RemoveAsync(IReadOnlyList<string> invalid, CancellationToken cancellationToken)
    {
        if (invalid.Count == 0)
        {
            return 0;
        }

        var devices = await _db.Devices
            .Where(x => invalid.Contains(x.Token))
            .ToListAsync(cancellationToken);
        _db.Devices.RemoveRange(devices);

        try
        {
            await _db.SaveChangesAsync(cancellationToken);
            return devices.Count;
        }
        catch (DbUpdateConcurrencyException)
        {
            // One of them changed hands or was removed: the next alert tries again.
            _db.ChangeTracker.Clear();
            return 0;
        }
    }
}
