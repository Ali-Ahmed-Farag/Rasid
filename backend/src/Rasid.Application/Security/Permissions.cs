using Rasid.Domain.Enums;

namespace Rasid.Application.Security;

/// <summary>
/// مصفوفة الصلاحيات في مكان واحد (BD-70). Reviewer وAdmin منفصلين بدون وراثة:
/// لو الفريق غيّر رأيه (X-10) بيتبدّل هنا بس.
/// </summary>
public static class Permissions
{
    /// <summary>أي مستخدم داخل بأي دور (me، logout).</summary>
    public const string Session = "session";

    /// <summary>موارد المالك: فحوصاتي وبلاغاتي وأجهزتي وحذف بياناتي. دور User بس.</summary>
    public const string OwnResources = "own-resources";

    public const string ReviewerArea = "reviewer-area";

    public const string AdminArea = "admin-area";

    private static readonly IReadOnlyDictionary<string, UserRole[]> Matrix =
        new Dictionary<string, UserRole[]>
        {
            [Session] = [UserRole.User, UserRole.Reviewer, UserRole.Admin],
            [OwnResources] = [UserRole.User],
            [ReviewerArea] = [UserRole.Reviewer],
            [AdminArea] = [UserRole.Admin],
        };

    public static IReadOnlyCollection<string> All => Matrix.Keys.ToArray();

    public static IReadOnlyCollection<UserRole> RolesFor(string policy) =>
        Matrix.TryGetValue(policy, out var roles)
            ? roles
            : throw new ArgumentException($"Unknown permission policy: {policy}", nameof(policy));

    public static bool IsAllowed(string policy, UserRole role) => RolesFor(policy).Contains(role);
}
