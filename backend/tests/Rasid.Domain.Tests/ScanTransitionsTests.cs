using Rasid.Domain.Common;
using Rasid.Domain.Enums;
using Rasid.Domain.Rules;

namespace Rasid.Domain.Tests;

public class ScanTransitionsTests
{
    // المرجع المستقل (قسم 6.1 في الـ Spec): ست انتقالات بس مسموحة.
    private static readonly HashSet<(ScanStatus, ScanStatus)> Expected =
    [
        (ScanStatus.Pending, ScanStatus.Processing),
        (ScanStatus.Pending, ScanStatus.Failed),
        (ScanStatus.Pending, ScanStatus.Cancelled),
        (ScanStatus.Processing, ScanStatus.Completed),
        (ScanStatus.Processing, ScanStatus.Failed),
        (ScanStatus.Processing, ScanStatus.Cancelled),
    ];

    public static IEnumerable<object[]> AllPairs()
    {
        foreach (var from in Enum.GetValues<ScanStatus>())
        {
            foreach (var to in Enum.GetValues<ScanStatus>())
            {
                yield return new object[] { from, to };
            }
        }
    }

    [Theory]
    [MemberData(nameof(AllPairs))]
    public void Every_pair_matches_the_reference_matrix(ScanStatus from, ScanStatus to)
    {
        ScanTransitions.IsAllowed(from, to).Should().Be(Expected.Contains((from, to)));
    }

    [Theory]
    [InlineData(ScanStatus.Completed)]
    [InlineData(ScanStatus.Failed)]
    [InlineData(ScanStatus.Cancelled)]
    public void Terminal_states_have_no_way_out(ScanStatus terminal)
    {
        ScanTransitions.IsTerminal(terminal).Should().BeTrue();

        foreach (var to in Enum.GetValues<ScanStatus>())
        {
            ScanTransitions.IsAllowed(terminal, to).Should().BeFalse();
        }
    }

    [Theory]
    [InlineData(ScanStatus.Pending)]
    [InlineData(ScanStatus.Processing)]
    public void Active_states_are_not_terminal(ScanStatus active)
    {
        ScanTransitions.IsTerminal(active).Should().BeFalse();
    }

    [Fact]
    public void EnsureAllowed_throws_with_the_offending_states()
    {
        Action act = () => ScanTransitions.EnsureAllowed(ScanStatus.Completed, ScanStatus.Pending);

        var exception = act.Should().Throw<InvalidStateTransitionException>().Which;

        exception.Entity.Should().Be("Scan");
        exception.From.Should().Be("Completed");
        exception.To.Should().Be("Pending");
    }

    [Fact]
    public void EnsureAllowed_accepts_an_allowed_transition()
    {
        Action act = () => ScanTransitions.EnsureAllowed(ScanStatus.Pending, ScanStatus.Processing);

        act.Should().NotThrow();
    }
}