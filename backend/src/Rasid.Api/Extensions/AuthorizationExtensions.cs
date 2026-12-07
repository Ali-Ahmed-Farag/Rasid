using System.Security.Claims;
using Rasid.Application.Security;
using Rasid.Domain.Enums;

namespace Rasid.Api.Extensions;

public static class AuthorizationExtensions
{
    /// <summary>policy لكل صف في Permissions. الدور هنا من الـ DB (اتبدّل في OnTokenValidated).</summary>
    public static IServiceCollection AddRasidAuthorization(this IServiceCollection services)
    {
        services.AddAuthorization(options =>
        {
            foreach (var policy in Permissions.All)
            {
                options.AddPolicy(policy, builder => builder
                    .RequireAuthenticatedUser()
                    .RequireAssertion(context => IsAllowed(context.User, policy)));
            }
        });

        return services;
    }

    private static bool IsAllowed(ClaimsPrincipal user, string policy) =>
        Enum.TryParse<UserRole>(user.FindFirst(TokenClaims.Role)?.Value, ignoreCase: false, out var role)
        && Enum.IsDefined(role)
        && Permissions.IsAllowed(policy, role);
}
