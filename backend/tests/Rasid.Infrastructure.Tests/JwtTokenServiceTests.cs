using System.IdentityModel.Tokens.Jwt;
using System.Text;
using System.Text.RegularExpressions;
using Microsoft.IdentityModel.Tokens;
using Rasid.Application.Options;
using Rasid.Application.Security;
using Rasid.Domain.Entities;
using Rasid.Domain.Enums;
using Rasid.Infrastructure.Services;
using Rasid.Infrastructure.Tests.TestSupport;

namespace Rasid.Infrastructure.Tests;

public class JwtTokenServiceTests
{
    // مفاتيح الاختبار بتتولّد وقت التشغيل (مش literals) عشان أدوات فحص الأسرار ما تتلخبطش.
    private static readonly string Key = new('k', 32); // 32 بايت

    private static readonly DateTime Now = new(2026, 12, 2, 10, 0, 0, DateTimeKind.Utc);

    private static JwtOptions TestOptions(string? key = null, int minutes = 15) => new()
    {
        Issuer = "rasid-test",
        Audience = "rasid-clients-test",
        SigningKey = key ?? Key,
        AccessTokenMinutes = minutes,
    };

    private static JwtTokenService Create(JwtOptions? options = null) =>
        new(Microsoft.Extensions.Options.Options.Create(options ?? TestOptions()), new FakeClock(Now));

    private static User NewUser(UserRole role = UserRole.User) =>
        User.CreateWithRole("ali@example.com", "Ali", "hash", role, Now);

    private static JwtSecurityToken Read(string token) => new JwtSecurityTokenHandler().ReadJwtToken(token);

    // ---------- claims ----------

    [Fact]
    public void Access_token_carries_sub_role_sid_and_jti()
    {
        var user = NewUser();
        var sessionId = Guid.NewGuid();

        var jwt = Read(Create().CreateAccessToken(user, sessionId));

        jwt.Claims.Single(c => c.Type == TokenClaims.Subject).Value.Should().Be(user.Id.ToString());
        jwt.Claims.Single(c => c.Type == TokenClaims.Role).Value.Should().Be("User");
        jwt.Claims.Single(c => c.Type == TokenClaims.SessionId).Value.Should().Be(sessionId.ToString());
        Guid.TryParse(jwt.Claims.Single(c => c.Type == TokenClaims.TokenId).Value, out _).Should().BeTrue();
    }

    [Fact]
    public void Role_claim_follows_the_user_role()
    {
        var jwt = Read(Create().CreateAccessToken(NewUser(UserRole.Admin), Guid.NewGuid()));

        jwt.Claims.Single(c => c.Type == TokenClaims.Role).Value.Should().Be("Admin");
    }

    [Fact]
    public void Token_is_signed_with_HS256()
    {
        var jwt = Read(Create().CreateAccessToken(NewUser(), Guid.NewGuid()));

        jwt.Header.Alg.Should().Be("HS256");
    }

    [Fact]
    public void Token_expires_after_15_minutes_by_default()
    {
        var jwt = Read(Create().CreateAccessToken(NewUser(), Guid.NewGuid()));

        jwt.ValidFrom.Should().Be(Now);
        jwt.ValidTo.Should().Be(Now.AddMinutes(15));
    }

    [Fact]
    public void Lifetime_follows_the_configured_minutes()
    {
        var service = Create(TestOptions(minutes: 5));

        Read(service.CreateAccessToken(NewUser(), Guid.NewGuid())).ValidTo.Should().Be(Now.AddMinutes(5));
        service.AccessTokenLifetimeSeconds.Should().Be(300);
    }

    [Fact]
    public void Default_lifetime_is_900_seconds()
    {
        Create().AccessTokenLifetimeSeconds.Should().Be(900);
    }

    [Fact]
    public void Issuer_and_audience_come_from_options()
    {
        var jwt = Read(Create().CreateAccessToken(NewUser(), Guid.NewGuid()));

        jwt.Issuer.Should().Be("rasid-test");
        jwt.Audiences.Should().ContainSingle().Which.Should().Be("rasid-clients-test");
    }

    [Fact]
    public void Each_token_gets_a_unique_jti()
    {
        var service = Create();
        var user = NewUser();
        var sessionId = Guid.NewGuid();

        var first = Read(service.CreateAccessToken(user, sessionId)).Id;
        var second = Read(service.CreateAccessToken(user, sessionId)).Id;

        first.Should().NotBe(second);
    }

    // ---------- التوقيع ----------

    private static TokenValidationParameters ParametersFor(string key) => new()
    {
        ValidateIssuer = true,
        ValidIssuer = "rasid-test",
        ValidateAudience = true,
        ValidAudience = "rasid-clients-test",
        ValidateLifetime = false,
        IssuerSigningKey = new SymmetricSecurityKey(Encoding.UTF8.GetBytes(key)),
    };

    [Fact]
    public void Token_validates_with_the_configured_key()
    {
        var token = Create().CreateAccessToken(NewUser(), Guid.NewGuid());

        var act = () => new JwtSecurityTokenHandler().ValidateToken(token, ParametersFor(Key), out _);

        act.Should().NotThrow();
    }

    [Fact]
    public void Token_is_rejected_with_a_different_key()
    {
        var token = Create().CreateAccessToken(NewUser(), Guid.NewGuid());

        var act = () => new JwtSecurityTokenHandler()
            .ValidateToken(token, ParametersFor(new string('f', 32)), out _);

        act.Should().Throw<SecurityTokenException>();
    }

    // ---------- طول المفتاح ----------

    [Theory]
    [InlineData(0)]
    [InlineData(31)]
    public void Key_shorter_than_32_bytes_is_rejected(int length)
    {
        var act = () => Create(TestOptions(new string('k', length)));

        act.Should().Throw<InvalidOperationException>();
    }

    [Fact]
    public void Key_of_exactly_32_ascii_bytes_is_accepted()
    {
        var act = () => Create(TestOptions(new string('k', 32)));

        act.Should().NotThrow();
    }

    [Fact]
    public void Key_length_is_measured_in_bytes_not_characters()
    {
        // 16 حرف عربي = 32 بايت UTF-8
        var act = () => Create(TestOptions(new string('ا', 16)));

        act.Should().NotThrow();
    }

    [Fact]
    public void Rejection_message_does_not_leak_the_key()
    {
        var shortKey = new string('s', 20);

        var act = () => Create(TestOptions(shortKey));

        act.Should().Throw<InvalidOperationException>().Which.Message.Should().NotContain(shortKey);
    }

    // ---------- الـ refresh token والـ hash ----------

    [Fact]
    public void Refresh_token_is_256_bits_of_url_safe_base64()
    {
        var token = Create().GenerateRefreshToken();

        Base64UrlEncoder.DecodeBytes(token).Should().HaveCount(32);
        token.Should().NotContainAny("+", "/", "=");
    }

    [Fact]
    public void Refresh_tokens_are_unique()
    {
        var service = Create();

        var tokens = Enumerable.Range(0, 100).Select(_ => service.GenerateRefreshToken()).ToArray();

        tokens.Distinct().Should().HaveCount(100);
    }

    [Fact]
    public void Hash_matches_the_known_sha256_vector()
    {
        Create().Hash("abc").Should().Be("ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad");
    }

    [Fact]
    public void Hash_is_64_lowercase_hex_characters()
    {
        var hash = Create().Hash(Create().GenerateRefreshToken());

        hash.Should().HaveLength(64);
        Regex.IsMatch(hash, "^[0-9a-f]{64}$").Should().BeTrue();
    }

    [Fact]
    public void Hash_is_deterministic_and_input_sensitive()
    {
        var service = Create();

        service.Hash("token-a").Should().Be(service.Hash("token-a"));
        service.Hash("token-a").Should().NotBe(service.Hash("token-b"));
    }
}
