using Rasid.Application.Interfaces;
using Rasid.Application.Security;
using Rasid.Domain.Enums;

namespace Rasid.Api.Services;

/// <summary>المستخدم الحالي من الـ principal. الدور هنا جاي من الـ DB (اتبدّل في OnTokenValidated).</summary>
public sealed class CurrentUser : ICurrentUser
{
    private readonly IHttpContextAccessor _accessor;

    public CurrentUser(IHttpContextAccessor accessor)
    {
        _accessor = accessor;
    }

    public Guid? UserId => ReadGuid(TokenClaims.Subject);

    public Guid? SessionId => ReadGuid(TokenClaims.SessionId);

    public UserRole? Role
    {
        get
        {
            var value = _accessor.HttpContext?.User.FindFirst(TokenClaims.Role)?.Value;

            return Enum.TryParse<UserRole>(value, ignoreCase: false, out var role) && Enum.IsDefined(role)
                ? role
                : null;
        }
    }

    public bool IsAuthenticated =>
        _accessor.HttpContext?.User.Identity?.IsAuthenticated == true && UserId.HasValue;

    public bool IsReviewer => Role == UserRole.Reviewer;

    public bool IsAdmin => Role == UserRole.Admin;

    private Guid? ReadGuid(string claimType) =>
        Guid.TryParse(_accessor.HttpContext?.User.FindFirst(claimType)?.Value, out var id) ? id : null;
}
