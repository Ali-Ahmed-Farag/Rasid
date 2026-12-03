using Rasid.Domain.Enums;

namespace Rasid.Application.Interfaces;

/// <summary>المستخدم الحالي من الـ JWT. التنفيذ في Api (بدون وراثة بين الأدوار).</summary>
public interface ICurrentUser
{
    Guid? UserId { get; }

    Guid? SessionId { get; }

    UserRole? Role { get; }

    bool IsAuthenticated { get; }

    bool IsReviewer { get; }

    bool IsAdmin { get; }
}
