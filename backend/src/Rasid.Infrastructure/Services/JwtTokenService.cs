using System.IdentityModel.Tokens.Jwt;
using System.Security.Claims;
using System.Security.Cryptography;
using System.Text;
using Microsoft.Extensions.Options;
using Microsoft.IdentityModel.Tokens;
using Rasid.Application.Interfaces;
using Rasid.Application.Options;
using Rasid.Application.Security;
using Rasid.Domain.Entities;

namespace Rasid.Infrastructure.Services;

/// <summary>
/// الخدمة دي عمدًا مش بتاخد logger: ممنوع أي رمز أو مفتاح يوصل لأي log (BD-84).
/// فيه اختبار معماري بيمنع الاعتماد على Logging/Serilog هنا.
/// </summary>
public sealed class JwtTokenService : ITokenService
{
    private static readonly JwtSecurityTokenHandler Handler = new();

    private readonly JwtOptions _options;
    private readonly IClock _clock;
    private readonly SigningCredentials _credentials;

    public JwtTokenService(IOptions<JwtOptions> options, IClock clock)
    {
        _options = options.Value;
        _clock = clock;

        var keyBytes = Encoding.UTF8.GetBytes(_options.SigningKey ?? string.Empty);

        // الرسالة من غير المفتاح نفسه.
        if (keyBytes.Length < JwtOptions.MinSigningKeyBytes)
        {
            throw new InvalidOperationException(
                $"The JWT signing key must be at least {JwtOptions.MinSigningKeyBytes} bytes.");
        }

        _credentials = new SigningCredentials(new SymmetricSecurityKey(keyBytes), SecurityAlgorithms.HmacSha256);
    }

    public int AccessTokenLifetimeSeconds => _options.AccessTokenMinutes * 60;

    public string CreateAccessToken(User user, Guid sessionId)
    {
        var now = _clock.UtcNow;

        var claims = new[]
        {
            new Claim(TokenClaims.Subject, user.Id.ToString()),
            new Claim(TokenClaims.Role, user.Role.ToString()),
            new Claim(TokenClaims.SessionId, sessionId.ToString()),
            new Claim(TokenClaims.TokenId, Guid.NewGuid().ToString()),
        };

        var token = new JwtSecurityToken(
            issuer: _options.Issuer,
            audience: _options.Audience,
            claims: claims,
            notBefore: now,
            expires: now.AddMinutes(_options.AccessTokenMinutes),
            signingCredentials: _credentials);

        return Handler.WriteToken(token);
    }

    public string GenerateRefreshToken() => Base64UrlEncoder.Encode(RandomNumberGenerator.GetBytes(32));

    public string Hash(string token) =>
        Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(token))).ToLowerInvariant();
}
