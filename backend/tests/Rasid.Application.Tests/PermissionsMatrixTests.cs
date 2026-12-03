using Rasid.Application.Security;
using Rasid.Domain.Enums;

namespace Rasid.Application.Tests;

public class PermissionsMatrixTests
{
    public static TheoryData<string, UserRole, bool> Matrix() => new()
    {
        { Permissions.Session, UserRole.User, true },
        { Permissions.Session, UserRole.Reviewer, true },
        { Permissions.Session, UserRole.Admin, true },
        { Permissions.OwnResources, UserRole.User, true },
        { Permissions.OwnResources, UserRole.Reviewer, false },
        { Permissions.OwnResources, UserRole.Admin, false },
        { Permissions.ReviewerArea, UserRole.User, false },
        { Permissions.ReviewerArea, UserRole.Reviewer, true },
        { Permissions.ReviewerArea, UserRole.Admin, false },
        { Permissions.AdminArea, UserRole.User, false },
        { Permissions.AdminArea, UserRole.Reviewer, false },
        { Permissions.AdminArea, UserRole.Admin, true },
    };

    [Theory]
    [MemberData(nameof(Matrix))]
    public void Policy_allows_exactly_the_expected_roles(string policy, UserRole role, bool expected)
    {
        Permissions.IsAllowed(policy, role).Should().Be(expected);
    }

    [Fact]
    public void Reviewer_and_Admin_are_separate_with_no_inheritance()
    {
        Permissions.IsAllowed(Permissions.ReviewerArea, UserRole.Admin).Should().BeFalse();
        Permissions.IsAllowed(Permissions.AdminArea, UserRole.Reviewer).Should().BeFalse();
    }

    [Fact]
    public void Unknown_policy_throws()
    {
        var act = () => Permissions.IsAllowed("does-not-exist", UserRole.Admin);

        act.Should().Throw<ArgumentException>();
    }

    [Fact]
    public void Every_policy_has_at_least_one_role()
    {
        Permissions.All.Should().HaveCount(4);

        foreach (var policy in Permissions.All)
        {
            Permissions.RolesFor(policy).Should().NotBeEmpty();
        }
    }
}
