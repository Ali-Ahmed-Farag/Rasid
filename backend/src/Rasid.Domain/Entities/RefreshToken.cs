using Rasid.Domain.Common;

namespace Rasid.Domain.Entities;

public class RefreshToken : BaseEntity
{
    public static readonly TimeSpan DefaultLifetime = TimeSpan.FromDays(30);

    private RefreshToken()
    {
        // لـ EF Core.
    }

    public Guid UserId { get; private set; }

    /// <summary>كل عائلة تدوير ليها نفس الـ SessionId.</summary>
    public Guid SessionId { get; private set; }

    /// <summary>SHA-256 hex (64 حرف). الرمز نفسه عمره ما بيتخزن.</summary>
    public string TokenHash { get; private set; } = string.Empty;

    public Guid? DeviceId { get; private set; }

    public DateTime CreatedAt { get; private set; }

    public DateTime ExpiresAt { get; private set; }

    public DateTime? RevokedAt { get; private set; }

    public Guid? ReplacedById { get; private set; }

    public bool IsRevoked => RevokedAt is not null;

    public bool IsExpired(DateTime now) => now >= ExpiresAt;

    public bool IsActive(DateTime now) => !IsRevoked && !IsExpired(now);

    public static RefreshToken Create(
        Guid userId,
        Guid sessionId,
        string tokenHash,
        Guid? deviceId,
        DateTime now,
        TimeSpan? lifetime = null)
    {
        return new RefreshToken
        {
            UserId = userId,
            SessionId = sessionId,
            TokenHash = tokenHash,
            DeviceId = deviceId,
            CreatedAt = now,
            ExpiresAt = now + (lifetime ?? DefaultLifetime),
        };
    }

    /// <summary>الإبطال idempotent: لو اتبطل قبل كده، الوقت الأول هو اللي بيفضل.</summary>
    public void Revoke(DateTime now, Guid? replacedById = null)
    {
        if (IsRevoked)
        {
            return;
        }

        RevokedAt = now;
        ReplacedById = replacedById;
    }
}
