using Rasid.Domain.Common;
using Rasid.Domain.Enums;

namespace Rasid.Domain.Entities;

public class User : BaseEntity
{
    private User()
    {
        // لـ EF Core.
    }

    public string Email { get; private set; } = string.Empty;

    public string DisplayName { get; private set; } = string.Empty;

    public string PasswordHash { get; private set; } = string.Empty;

    public UserRole Role { get; private set; }

    public UserStatus Status { get; private set; }

    public DateTime CreatedAt { get; private set; }

    public DateTime? UpdatedAt { get; private set; }

    /// <summary>التسجيل الذاتي دايمًا دور User وحالة Active. الإيميل بيتطبّع lowercase.</summary>
    public static User Create(string email, string displayName, string passwordHash, DateTime now)
    {
        return new User
        {
            Email = NormalizeEmail(email),
            DisplayName = displayName.Trim(),
            PasswordHash = passwordHash,
            Role = UserRole.User,
            Status = UserStatus.Active,
            CreatedAt = now,
        };
    }

    public static string NormalizeEmail(string email) => email.Trim().ToLowerInvariant();

    public void ChangeRole(UserRole role, DateTime now)
    {
        Role = role;
        UpdatedAt = now;
    }

    /// <summary>للـ seed بس: أول Admin وحسابات التطوير.</summary>
    public static User CreateWithRole(
        string email,
        string displayName,
        string passwordHash,
        UserRole role,
        DateTime now)
    {
        var user = Create(email, displayName, passwordHash, now);
        user.Role = role;
        return user;
    }
}
