using Rasid.Domain.Entities;

namespace Rasid.Application.Interfaces;

public interface ITokenService
{
    int AccessTokenLifetimeSeconds { get; }

    /// <summary>HS256، claims: sub وrole وsid وjti (BD-71).</summary>
    string CreateAccessToken(User user, Guid sessionId);

    /// <summary>256 bit عشوائي.</summary>
    string GenerateRefreshToken();

    /// <summary>SHA-256 بصيغة hex (64 حرف). ده اللي بيتخزن بدل الرمز.</summary>
    string Hash(string token);
}
