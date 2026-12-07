using System.Security.Claims;
using Microsoft.AspNetCore.Authentication.JwtBearer;
using Microsoft.EntityFrameworkCore;
using Rasid.Application.Interfaces;
using Rasid.Application.Security;
using Rasid.Domain.Enums;

namespace Rasid.Api.Security;

/// <summary>
/// بعد ما التوكن يتحقق توقيعه وصلاحيته: نتأكد من الـ DB إن المستخدم لسه موجود وActive،
/// وبنبدّل claim الدور بالدور الحالي من الـ DB (BD-73). تغيير الدور بيسري فورًا.
/// </summary>
public static class DbUserTokenValidation
{
    public static async Task ValidateAsync(TokenValidatedContext context)
    {
        var principal = context.Principal;
        var identity = principal?.Identity as ClaimsIdentity;

        if (principal is null
            || identity is null
            || !Guid.TryParse(principal.FindFirst(TokenClaims.Subject)?.Value, out var userId))
        {
            context.Fail("Invalid subject.");
            return;
        }

        var db = context.HttpContext.RequestServices.GetRequiredService<IAppDbContext>();

        var user = await db.Users
            .AsNoTracking()
            .Where(u => u.Id == userId)
            .Select(u => new { u.Role, u.Status })
            .FirstOrDefaultAsync(context.HttpContext.RequestAborted);

        if (user is null || user.Status != UserStatus.Active)
        {
            context.Fail("The user is not active.");
            return;
        }

        foreach (var claim in identity.FindAll(TokenClaims.Role).ToList())
        {
            identity.RemoveClaim(claim);
        }

        identity.AddClaim(new Claim(TokenClaims.Role, user.Role.ToString()));
    }
}
