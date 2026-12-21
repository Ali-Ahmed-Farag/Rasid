using System.Text.RegularExpressions;
using Rasid.Application.Common.Exceptions;
using Rasid.Application.Options;
using Rasid.Infrastructure.Pii;

namespace Rasid.Infrastructure.Tests.Pii;

/// <summary>Scenarios from HANDOFF section 5.1 (same as DE's test_partial_redaction.py).</summary>
public class PartialRedactionGuardTests
{
    private static Scrubber Real() => new(new PiiPatternsProvider(
        Microsoft.Extensions.Options.Options.Create(new PiiOptions { PatternsPath = PiiContractFiles.PatternsPath })));

    private static PiiPatternDefinition P(string id, string regex, string replacement) =>
        new(id, new Regex(regex, RegexOptions.NonBacktracking | RegexOptions.CultureInvariant), replacement);

    private static Scrubber Custom(params PiiPatternDefinition[] patterns) => new("test-1", patterns);

    private static void AssertFailsClosed(Scrubber scrubber, string input)
    {
        var act = () => scrubber.Scrub(input);

        act.Should().Throw<ScrubFailedException>().Which.InnerException.Should().BeNull();
    }

    public static IEnumerable<object[]> OverBoundInputs() => new[]
    {
        new object[] { "token " + new string('a', 129) },
        new object[] { "token " + new string('a', 127) + "\uD83D\uDE00" },
        new object[] { "id 123456789012345678901" },
        new object[] { "card " + new string('4', 20) },
        new object[] { "account " + new string('A', 35) },
        new object[] { "token " + new string('a', 128) + "@x.com_SECRET9" },
    };

    [Theory]
    [MemberData(nameof(OverBoundInputs))]
    public void Value_that_continues_past_the_merged_span_fails_closed(string input)
    {
        AssertFailsClosed(Real(), input);
    }

    [Fact]
    public void Delimiter_after_the_merged_span_succeeds()
    {
        var input = "token " + new string('a', 128) + "@x.com _SECRET9";

        Real().Scrub(input).Text.Should().Be("[TOKEN] _SECRET9");
    }

    [Fact]
    public void Non_delimiter_after_a_guarded_span_fails_closed()
    {
        AssertFailsClosed(Custom(P("token_labeled", "tok[0-9]{3}", "[TOKEN]")), "tok123z");
    }

    [Fact]
    public void Guarded_match_covered_by_a_larger_exempt_span_succeeds()
    {
        var scrubber = Custom(
            P("token_labeled", "tok[0-9]{3}", "[TOKEN]"),
            P("email", "tok[0-9]{3}z", "[TOKEN]"));

        scrubber.Scrub("tok123z").Text.Should().Be("[TOKEN]");
    }

    [Theory]
    [InlineData(' ')]
    [InlineData('\t')]
    [InlineData('\u00a0')]
    [InlineData('\n')]
    [InlineData('\r')]
    [InlineData('\u060C')]
    [InlineData('.')]
    [InlineData(';')]
    [InlineData(':')]
    [InlineData('!')]
    [InlineData('\u061F')]
    [InlineData(',')]
    [InlineData('?')]
    public void Every_approved_delimiter_is_accepted(char delimiter)
    {
        var scrubber = Custom(P("token_labeled", "tok[0-9]{3}", "[TOKEN]"));

        scrubber.Scrub("tok123" + delimiter).Text.Should().Be("[TOKEN]" + delimiter);
    }

    [Fact]
    public void Diacritic_after_the_value_is_not_a_continuation()
    {
        Real().Scrub("token abc12345\u064E").Text.Should().Be("[TOKEN]\u064E");
    }

    [Fact]
    public void Windows_line_ending_after_the_value_is_accepted()
    {
        Real().Scrub("password abc12345\r\n").Text.Should().Be("[SECRET]\r\n");
    }

    [Fact]
    public void Exempt_pattern_followed_by_a_non_delimiter_succeeds()
    {
        Custom(P("email", "EM[0-9]{3}", "[EMAIL]")).Scrub("EM123z").Text.Should().Be("[EMAIL]z");
    }
}