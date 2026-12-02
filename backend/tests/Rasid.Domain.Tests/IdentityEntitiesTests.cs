using Rasid.Domain.Entities;
using Rasid.Domain.Enums;

namespace Rasid.Domain.Tests;

public class IdentityEntitiesTests
{
    private static readonly DateTime Now = new(2026, 12, 2, 10, 0, 0, DateTimeKind.Utc);

    [Fact]
    public void User_create_normalizes_email_and_defaults_to_active_user()
    {
        var user = User.Create("  Ali@Example.COM ", " Ali ", "hash", Now);

        user.Email.Should().Be("ali@example.com");
        user.DisplayName.Should().Be("Ali");
        user.Role.Should().Be(UserRole.User);
        user.Status.Should().Be(UserStatus.Active);
        user.CreatedAt.Should().Be(Now);
        user.UpdatedAt.Should().BeNull();
        user.Id.Should().NotBe(Guid.Empty);
    }

    [Fact]
    public void User_change_role_sets_role_and_updated_at()
    {
        var user = User.Create("a@b.com", "Ab", "hash", Now);

        user.ChangeRole(UserRole.Reviewer, Now.AddMinutes(5));

        user.Role.Should().Be(UserRole.Reviewer);
        user.UpdatedAt.Should().Be(Now.AddMinutes(5));
    }

    [Fact]
    public void Refresh_token_expires_after_30_days_by_default()
    {
        var token = RefreshToken.Create(Guid.NewGuid(), Guid.NewGuid(), new string('a', 64), null, Now);

        token.ExpiresAt.Should().Be(Now.AddDays(30));
        token.IsActive(Now).Should().BeTrue();
        token.IsExpired(Now.AddDays(30).AddTicks(-1)).Should().BeFalse();
        token.IsExpired(Now.AddDays(30)).Should().BeTrue();
        token.IsActive(Now.AddDays(31)).Should().BeFalse();
    }

    [Fact]
    public void Refresh_token_revoke_marks_it_inactive_and_records_replacement()
    {
        var token = RefreshToken.Create(Guid.NewGuid(), Guid.NewGuid(), new string('a', 64), null, Now);
        var replacement = Guid.NewGuid();

        token.Revoke(Now.AddMinutes(1), replacement);

        token.IsRevoked.Should().BeTrue();
        token.IsActive(Now.AddMinutes(2)).Should().BeFalse();
        token.RevokedAt.Should().Be(Now.AddMinutes(1));
        token.ReplacedById.Should().Be(replacement);
    }

    [Fact]
    public void Refresh_token_revoke_is_idempotent()
    {
        var token = RefreshToken.Create(Guid.NewGuid(), Guid.NewGuid(), new string('a', 64), null, Now);
        var first = Guid.NewGuid();

        token.Revoke(Now.AddMinutes(1), first);
        token.Revoke(Now.AddMinutes(9), Guid.NewGuid());

        token.RevokedAt.Should().Be(Now.AddMinutes(1));
        token.ReplacedById.Should().Be(first);
    }

    [Fact]
    public void Audit_log_create_keeps_all_fields()
    {
        var actor = Guid.NewGuid();

        var log = AuditLog.Create(actor, "auth.refresh_reuse", "User", "123", Now);

        log.ActorId.Should().Be(actor);
        log.Action.Should().Be("auth.refresh_reuse");
        log.TargetType.Should().Be("User");
        log.TargetId.Should().Be("123");
        log.CreatedAt.Should().Be(Now);
    }
}
