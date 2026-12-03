using Rasid.Application.Common;

namespace Rasid.Application.Tests;

public class AuditActionsTests
{
    [Fact]
    public void All_actions_fit_the_column_and_follow_the_naming_pattern()
    {
        AuditActions.All.Should().Contain(AuditActions.AuthRefreshReuse);

        foreach (var action in AuditActions.All)
        {
            action.Length.Should().BeLessThanOrEqualTo(50);
            action.Should().MatchRegex("^[a-z]+\\.[a-z_]+$");
        }
    }
}
