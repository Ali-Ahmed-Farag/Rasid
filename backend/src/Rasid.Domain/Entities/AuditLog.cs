using Rasid.Domain.Common;

namespace Rasid.Domain.Entities;

/// <summary>سجل تدقيق بدون محتوى. ActorId بدون FK عمدًا عشان حذف المستخدم ما يكسرش السجل.</summary>
public class AuditLog : BaseEntity
{
    private AuditLog()
    {
        // لـ EF Core.
    }

    public Guid ActorId { get; private set; }

    public string Action { get; private set; } = string.Empty;

    public string? TargetType { get; private set; }

    public string? TargetId { get; private set; }

    public DateTime CreatedAt { get; private set; }

    public static AuditLog Create(
        Guid actorId,
        string action,
        string? targetType,
        string? targetId,
        DateTime now)
    {
        return new AuditLog
        {
            ActorId = actorId,
            Action = action,
            TargetType = targetType,
            TargetId = targetId,
            CreatedAt = now,
        };
    }
}
