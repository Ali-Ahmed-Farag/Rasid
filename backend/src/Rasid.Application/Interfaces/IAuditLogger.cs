namespace Rasid.Application.Interfaces;

public interface IAuditLogger
{
    /// <summary>
    /// ActorId صريح لأن بعض الأحداث (زي auth.refresh_reuse) بتحصل من غير مستخدم داخل.
    /// ممنوع أي محتوى أو رموز في الحقول دي.
    /// </summary>
    Task LogAsync(
        Guid actorId,
        string action,
        string? targetType = null,
        string? targetId = null,
        CancellationToken cancellationToken = default);
}
