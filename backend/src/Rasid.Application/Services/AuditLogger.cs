using Rasid.Application.Common;
using Rasid.Application.Interfaces;
using Rasid.Domain.Entities;

namespace Rasid.Application.Services;

/// <summary>
/// بيكتب في AuditLogs وبيعمل SaveChanges. أي تغييرات تانية معلّقة على نفس الـ context
/// (زي إبطال الرموز) بتتحفظ معاه في معاملة واحدة. بدون محتوى ولا رموز.
/// </summary>
public sealed class AuditLogger : IAuditLogger
{
    private readonly IAppDbContext _db;
    private readonly IClock _clock;

    public AuditLogger(IAppDbContext db, IClock clock)
    {
        _db = db;
        _clock = clock;
    }

    public async Task LogAsync(
        Guid actorId,
        string action,
        string? targetType = null,
        string? targetId = null,
        CancellationToken cancellationToken = default)
    {
        if (!AuditActions.All.Contains(action))
        {
            throw new ArgumentException($"Unknown audit action: {action}", nameof(action));
        }

        _db.AuditLogs.Add(AuditLog.Create(actorId, action, targetType, targetId, _clock.UtcNow));

        await _db.SaveChangesAsync(cancellationToken);
    }
}
