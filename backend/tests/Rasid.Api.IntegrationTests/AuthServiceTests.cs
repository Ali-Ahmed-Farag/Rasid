using System.IdentityModel.Tokens.Jwt;
using Microsoft.EntityFrameworkCore;
using Rasid.Api.IntegrationTests.Fixtures;
using Rasid.Api.IntegrationTests.TestSupport;
using Rasid.Application.Common;
using Rasid.Application.Common.Exceptions;
using Rasid.Application.DTOs.Auth;
using Rasid.Application.Security;

namespace Rasid.Api.IntegrationTests;

[Collection(SqlServerCollection.Name)]
public class AuthServiceTests
{
    private const string Password = "Passw0rdX";
    private const string Email = "ali@example.com";

    private readonly SqlServerFixture _fixture;

    public AuthServiceTests(SqlServerFixture fixture)
    {
        _fixture = fixture;
    }

    private async Task<AuthHarness> NewHarnessAsync() => new(await _fixture.CreateMigratedDatabaseAsync());

    private static RegisterRequest RegisterRequestFor(string email = Email) => new(email, Password, "Ali");

    private static Task<AuthResponse> RegisterAsync(AuthHarness h, string email = Email) =>
        h.NewService().RegisterAsync(RegisterRequestFor(email));

    private static Task<AuthResponse> LoginAsync(AuthHarness h, string email = Email, string password = Password) =>
        h.NewService().LoginAsync(new LoginRequest(email, password));

    private static async Task<Exception?> AttemptAsync(Func<Task> action)
    {
        try
        {
            await action();
            return null;
        }
        catch (Exception ex)
        {
            return ex;
        }
    }

    // ================= register =================

    [Fact]
    public async Task Register_creates_a_user_with_a_normalized_email_and_a_session()
    {
        await using var h = await NewHarnessAsync();

        var response = await RegisterAsync(h, "Ali@Example.COM");

        response.User.Email.Should().Be("ali@example.com");
        response.User.Role.Should().Be("User");
        response.AccessToken.Should().NotBeNullOrEmpty();
        response.RefreshToken.Should().NotBeNullOrEmpty();
        response.ExpiresInSeconds.Should().Be(900);

        var db = h.NewDb();
        var user = await db.Users.SingleAsync();
        user.Id.Should().Be(response.User.Id);
        user.DisplayName.Should().Be("Ali");
        user.PasswordHash.Should().NotBe(Password);
        (await db.RefreshTokens.CountAsync()).Should().Be(1);
    }

    [Fact]
    public async Task Register_stores_only_the_hash_of_the_refresh_token()
    {
        await using var h = await NewHarnessAsync();

        var response = await RegisterAsync(h);

        var stored = await h.NewDb().RefreshTokens.SingleAsync();
        stored.TokenHash.Should().Be(h.Tokens.Hash(response.RefreshToken));
        stored.TokenHash.Should().NotBe(response.RefreshToken);
    }

    [Fact]
    public async Task Register_with_a_duplicate_email_is_a_conflict_regardless_of_case()
    {
        await using var h = await NewHarnessAsync();
        await RegisterAsync(h);

        var exception = await Assert.ThrowsAsync<ConflictException>(() => RegisterAsync(h, "ALI@example.com"));

        exception.Code.Should().Be(ErrorCodes.Conflict);
        (await h.NewDb().Users.CountAsync()).Should().Be(1);
    }

    [Fact]
    public async Task Register_with_invalid_input_creates_nothing()
    {
        await using var h = await NewHarnessAsync();

        await Assert.ThrowsAsync<ValidationFailedException>(
            () => h.NewService().RegisterAsync(new RegisterRequest("bad", "short", "A")));

        (await h.NewDb().Users.CountAsync()).Should().Be(0);
    }

    [Fact]
    public async Task Two_parallel_registrations_of_the_same_email_produce_one_user_and_one_conflict()
    {
        await using var h = await NewHarnessAsync();

        var results = await Task.WhenAll(
            AttemptAsync(() => RegisterAsync(h)),
            AttemptAsync(() => RegisterAsync(h)));

        results.Count(r => r is null).Should().Be(1);
        results.Single(r => r is not null).Should().BeOfType<ConflictException>();
        (await h.NewDb().Users.CountAsync()).Should().Be(1);
    }

    // ================= login =================

    [Fact]
    public async Task Login_starts_a_new_session_each_time()
    {
        await using var h = await NewHarnessAsync();
        var registered = await RegisterAsync(h);

        var login = await LoginAsync(h);

        login.User.Id.Should().Be(registered.User.Id);
        login.RefreshToken.Should().NotBe(registered.RefreshToken);

        var tokens = await h.NewDb().RefreshTokens.ToListAsync();
        tokens.Should().HaveCount(2);
        tokens.Select(t => t.SessionId).Distinct().Should().HaveCount(2);
    }

    [Fact]
    public async Task Wrong_password_and_unknown_email_get_the_same_unauthorized_message()
    {
        await using var h = await NewHarnessAsync();
        await RegisterAsync(h);

        var wrongPassword = await Assert.ThrowsAsync<UnauthorizedException>(
            () => LoginAsync(h, Email, "Wrong1234"));
        var unknownEmail = await Assert.ThrowsAsync<UnauthorizedException>(
            () => LoginAsync(h, "nobody@example.com", Password));

        wrongPassword.Code.Should().Be(ErrorCodes.Unauthorized);
        wrongPassword.Message.Should().Be(unknownEmail.Message);
    }

    [Fact]
    public async Task Login_is_case_insensitive_on_the_email()
    {
        await using var h = await NewHarnessAsync();
        await RegisterAsync(h);

        var login = await LoginAsync(h, "ALI@EXAMPLE.COM");

        login.User.Email.Should().Be(Email);
    }

    // ================= refresh =================

    [Fact]
    public async Task Refresh_rotates_the_token_within_the_same_session()
    {
        await using var h = await NewHarnessAsync();
        var registered = await RegisterAsync(h);

        var refreshed = await h.NewService().RefreshAsync(new RefreshRequest(registered.RefreshToken));

        refreshed.RefreshToken.Should().NotBe(registered.RefreshToken);
        refreshed.AccessToken.Should().NotBeNullOrEmpty();

        var oldHash = h.Tokens.Hash(registered.RefreshToken);
        var newHash = h.Tokens.Hash(refreshed.RefreshToken);
        var db = h.NewDb();
        var old = await db.RefreshTokens.SingleAsync(t => t.TokenHash == oldHash);
        var next = await db.RefreshTokens.SingleAsync(t => t.TokenHash == newHash);

        old.IsRevoked.Should().BeTrue();
        old.ReplacedById.Should().Be(next.Id);
        next.IsRevoked.Should().BeFalse();
        next.SessionId.Should().Be(old.SessionId);

        var sid = new JwtSecurityTokenHandler().ReadJwtToken(refreshed.AccessToken)
            .Claims.Single(c => c.Type == TokenClaims.SessionId).Value;
        sid.Should().Be(old.SessionId.ToString());
    }

    [Fact]
    public async Task Refresh_with_an_unknown_token_is_unauthorized_and_not_audited()
    {
        await using var h = await NewHarnessAsync();
        await RegisterAsync(h);

        await Assert.ThrowsAsync<UnauthorizedException>(
            () => h.NewService().RefreshAsync(new RefreshRequest("not-a-real-token")));

        (await h.NewDb().AuditLogs.CountAsync()).Should().Be(0);
    }

    [Fact]
    public async Task Reusing_a_rotated_token_revokes_every_session_and_audits_it()
    {
        await using var h = await NewHarnessAsync();
        var sessionA = await RegisterAsync(h);
        await LoginAsync(h); // جلسة تانية

        await h.NewService().RefreshAsync(new RefreshRequest(sessionA.RefreshToken));

        var exception = await Assert.ThrowsAsync<UnauthorizedException>(
            () => h.NewService().RefreshAsync(new RefreshRequest(sessionA.RefreshToken)));

        exception.Code.Should().Be(ErrorCodes.Unauthorized);

        var db = h.NewDb();
        (await db.RefreshTokens.CountAsync(t => t.RevokedAt == null)).Should().Be(0);

        var audit = await db.AuditLogs.SingleAsync();
        audit.Action.Should().Be(AuditActions.AuthRefreshReuse);
        audit.ActorId.Should().Be(sessionA.User.Id);
        audit.TargetType.Should().Be("User");
        audit.TargetId.Should().Be(sessionA.User.Id.ToString());
    }

    [Fact]
    public async Task The_token_issued_before_reuse_detection_is_rejected_too()
    {
        await using var h = await NewHarnessAsync();
        var registered = await RegisterAsync(h);
        var rotated = await h.NewService().RefreshAsync(new RefreshRequest(registered.RefreshToken));

        await Assert.ThrowsAsync<UnauthorizedException>(
            () => h.NewService().RefreshAsync(new RefreshRequest(registered.RefreshToken)));

        await Assert.ThrowsAsync<UnauthorizedException>(
            () => h.NewService().RefreshAsync(new RefreshRequest(rotated.RefreshToken)));
    }

    [Fact]
    public async Task An_expired_token_is_unauthorized_without_touching_other_sessions()
    {
        await using var h = await NewHarnessAsync();
        var registered = await RegisterAsync(h);
        h.Clock.UtcNow = h.Clock.UtcNow.AddDays(31);

        await Assert.ThrowsAsync<UnauthorizedException>(
            () => h.NewService().RefreshAsync(new RefreshRequest(registered.RefreshToken)));

        var db = h.NewDb();
        (await db.AuditLogs.CountAsync()).Should().Be(0);
        (await db.RefreshTokens.SingleAsync()).IsRevoked.Should().BeFalse();
    }

    [Fact]
    public async Task Two_parallel_refreshes_with_the_same_token_let_exactly_one_through()
    {
        await using var h = await NewHarnessAsync();
        var registered = await RegisterAsync(h);

        var results = await Task.WhenAll(
            AttemptAsync(() => h.NewService().RefreshAsync(new RefreshRequest(registered.RefreshToken))),
            AttemptAsync(() => h.NewService().RefreshAsync(new RefreshRequest(registered.RefreshToken))));

        results.Count(r => r is null).Should().Be(1);
        results.Single(r => r is not null).Should().BeOfType<UnauthorizedException>();

        // الطلب التاني اتعامل معاه كإعادة استخدام: كل الجلسات اتبطلت وسجل واحد في الـ audit.
        var db = h.NewDb();
        (await db.RefreshTokens.CountAsync(t => t.RevokedAt == null)).Should().Be(0);
        (await db.AuditLogs.CountAsync(a => a.Action == AuditActions.AuthRefreshReuse)).Should().Be(1);
    }

    // ================= logout =================

    [Fact]
    public async Task Logout_revokes_the_whole_current_session_but_not_other_sessions()
    {
        await using var h = await NewHarnessAsync();
        var sessionA = await RegisterAsync(h);
        var sessionB = await LoginAsync(h);
        var rotated = await h.NewService().RefreshAsync(new RefreshRequest(sessionA.RefreshToken));

        await h.NewService(sessionA.User.Id).LogoutAsync(new LogoutRequest(rotated.RefreshToken));

        var hashA = h.Tokens.Hash(sessionA.RefreshToken);
        var hashB = h.Tokens.Hash(sessionB.RefreshToken);
        var db = h.NewDb();
        var sessionAId = (await db.RefreshTokens.SingleAsync(t => t.TokenHash == hashA)).SessionId;

        (await db.RefreshTokens.Where(t => t.SessionId == sessionAId).AllAsync(t => t.RevokedAt != null))
            .Should().BeTrue();
        (await db.RefreshTokens.SingleAsync(t => t.TokenHash == hashB)).IsRevoked.Should().BeFalse();
    }

    [Fact]
    public async Task Logout_with_an_unknown_token_is_a_silent_no_op()
    {
        await using var h = await NewHarnessAsync();
        var registered = await RegisterAsync(h);

        var act = () => h.NewService(registered.User.Id).LogoutAsync(new LogoutRequest("not-a-real-token"));

        await act.Should().NotThrowAsync();
    }

    [Fact]
    public async Task Logout_with_another_users_token_does_nothing()
    {
        await using var h = await NewHarnessAsync();
        var ali = await RegisterAsync(h);
        var bob = await RegisterAsync(h, "bob@example.com");

        await h.NewService(bob.User.Id).LogoutAsync(new LogoutRequest(ali.RefreshToken));

        var aliHash = h.Tokens.Hash(ali.RefreshToken);
        (await h.NewDb().RefreshTokens.SingleAsync(t => t.TokenHash == aliHash)).IsRevoked.Should().BeFalse();
    }

    [Fact]
    public async Task Logout_requires_an_authenticated_user()
    {
        await using var h = await NewHarnessAsync();
        var registered = await RegisterAsync(h);

        await Assert.ThrowsAsync<UnauthorizedException>(
            () => h.NewService().LogoutAsync(new LogoutRequest(registered.RefreshToken)));
    }

    // ================= me =================

    [Fact]
    public async Task Me_returns_the_current_user()
    {
        await using var h = await NewHarnessAsync();
        var registered = await RegisterAsync(h);

        var me = await h.NewService(registered.User.Id).GetMeAsync();

        me.Id.Should().Be(registered.User.Id);
        me.Email.Should().Be(Email);
        me.Role.Should().Be("User");
    }

    [Fact]
    public async Task Me_requires_an_authenticated_user()
    {
        await using var h = await NewHarnessAsync();

        await Assert.ThrowsAsync<UnauthorizedException>(() => h.NewService().GetMeAsync());
    }

    [Fact]
    public async Task Me_for_a_deleted_user_is_unauthorized()
    {
        await using var h = await NewHarnessAsync();

        await Assert.ThrowsAsync<UnauthorizedException>(() => h.NewService(Guid.NewGuid()).GetMeAsync());
    }

    // ================= audit logger =================

    [Fact]
    public async Task Audit_logger_persists_the_entry_with_the_clock_time()
    {
        await using var h = await NewHarnessAsync();
        var actor = Guid.NewGuid();

        await h.NewAuditLogger().LogAsync(actor, AuditActions.RoleChange, "User", "123");

        var entry = await h.NewDb().AuditLogs.SingleAsync();
        entry.ActorId.Should().Be(actor);
        entry.Action.Should().Be(AuditActions.RoleChange);
        entry.TargetType.Should().Be("User");
        entry.TargetId.Should().Be("123");
        entry.CreatedAt.Should().Be(h.Clock.UtcNow);
    }

    [Fact]
    public async Task Audit_logger_rejects_an_unknown_action()
    {
        await using var h = await NewHarnessAsync();

        await Assert.ThrowsAsync<ArgumentException>(
            () => h.NewAuditLogger().LogAsync(Guid.NewGuid(), "made.up_action"));

        (await h.NewDb().AuditLogs.CountAsync()).Should().Be(0);
    }
}
