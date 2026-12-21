using System.Text.RegularExpressions;
using Rasid.Application.Common.Exceptions;
using Rasid.Infrastructure.Pii;

namespace Rasid.Infrastructure.Tests.Pii;

public class GuardedOverlapTests
{
    private static PiiPatternDefinition P(string id, string regex, string replacement) =>
        new(id, new Regex(regex, RegexOptions.NonBacktracking), replacement);

    private static readonly Scrubber Scrubber = new("test-1", new[]
    {
        P("token_labeled", "tok[0-9]{3}", "[TOKEN]"),
        P("secret_labeled", "123zz", "[SECRET]"),
    });

    [Fact]
    public void Overlapping_guarded_matches_followed_by_a_continuation_fail_closed()
    {
        var act = () => Scrubber.Scrub("tok123zzQ");

        act.Should().Throw<ScrubFailedException>();
    }

    [Fact]
    public void Overlapping_guarded_matches_followed_by_a_delimiter_succeed()
    {
        Scrubber.Scrub("tok123zz ").Text.Should().Be("[TOKEN] ");
    }
}