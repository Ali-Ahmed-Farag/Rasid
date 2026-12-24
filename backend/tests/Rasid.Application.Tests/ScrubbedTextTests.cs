using Rasid.Application.Common;

namespace Rasid.Application.Tests;

public class ScrubbedTextTests
{
    private static readonly string Emoji = char.ConvertFromUtf32(0x1F600);

    [Theory]
    [InlineData("abc", 3, "abc")]
    [InlineData("abcd", 3, "abc")]
    [InlineData("ab [PHONE] cd", 5, "ab ")]
    [InlineData("ab [PHONE] cd", 9, "ab ")]
    [InlineData("ab [PHONE] cd", 10, "ab [PHONE]")]
    public void It_never_splits_a_placeholder(string text, int max, string expected)
    {
        ScrubbedText.Limit(text, max).Should().Be(expected);
    }

    [Fact]
    public void It_counts_code_points_and_keeps_surrogate_pairs_whole()
    {
        ScrubbedText.Limit(Emoji + Emoji + Emoji, 2).Should().Be(Emoji + Emoji);
    }

    [Theory]
    [InlineData("abc", 3, "abc")]
    [InlineData("abcd", 3, "abc")]
    [InlineData("ab [PHONE] cd", 9, "ab ")]
    [InlineData("ab [PHONE] cd", 10, "ab [PHONE]")]
    public void The_utf16_limit_never_splits_a_placeholder(string text, int max, string expected)
    {
        ScrubbedText.LimitUtf16(text, max).Should().Be(expected);
    }

    [Fact]
    public void The_utf16_limit_keeps_surrogate_pairs_whole()
    {
        ScrubbedText.LimitUtf16(Emoji + Emoji, 3).Should().Be(Emoji);
    }
}
