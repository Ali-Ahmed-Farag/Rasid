using Rasid.Domain.ValueObjects;

namespace Rasid.Domain.Tests;

public class LocalizedTextTests
{
    private static readonly string Emoji = char.ConvertFromUtf32(0x1F600);

    [Fact]
    public void Bilingual_keeps_both_texts_trimmed_in_a_fixed_order()
    {
        var text = LocalizedText.Bilingual("  مرحبا ", " hello ");

        text.Get("ar").Should().Be("مرحبا");
        text.Get("en").Should().Be("hello");
        text.IsBilingual.Should().BeTrue();
        text.Languages.Should().Equal("ar", "en");
    }

    [Fact]
    public void Single_language_is_not_bilingual()
    {
        var text = LocalizedText.Single("en", "hi");

        text.IsBilingual.Should().BeFalse();
        text.Languages.Should().Equal("en");
        text.Has("en").Should().BeTrue();
        text.Has("ar").Should().BeFalse();
        text.Get("ar").Should().BeNull();
    }

    [Fact]
    public void Language_keys_are_normalized()
    {
        var text = LocalizedText.Single("AR", "x");

        text.Has("ar").Should().BeTrue();
        text.Get("ar-EG").Should().Be("x");
    }

    [Theory]
    [InlineData("en", "hello")]
    [InlineData("en-US", "hello")]
    [InlineData("EN", "hello")]
    [InlineData("ar", "مرحبا")]
    [InlineData("ar-EG", "مرحبا")]
    [InlineData("fr", "مرحبا")]
    [InlineData("*", "مرحبا")]
    [InlineData("", "مرحبا")]
    [InlineData(null, "مرحبا")]
    public void Resolve_picks_the_requested_language_and_defaults_to_arabic(string? requested, string expected)
    {
        var text = LocalizedText.Bilingual("مرحبا", "hello");

        text.Resolve(requested).Should().Be(expected);
    }

    [Fact]
    public void Resolve_falls_back_to_whatever_language_exists()
    {
        LocalizedText.Single("en", "hi").Resolve("ar").Should().Be("hi");
        LocalizedText.Single("ar", "أهلا").Resolve("en").Should().Be("أهلا");
    }

    [Fact]
    public void Create_rejects_an_empty_map()
    {
        Action act = () => LocalizedText.Create(Array.Empty<KeyValuePair<string, string>>());

        act.Should().Throw<ArgumentException>();
    }

    [Theory]
    [InlineData("fr")]
    [InlineData("")]
    [InlineData("zz-ar")]
    public void Create_rejects_an_unsupported_language(string language)
    {
        Action act = () => LocalizedText.Single(language, "text");

        act.Should().Throw<ArgumentException>();
    }

    [Theory]
    [InlineData("")]
    [InlineData("   ")]
    public void Create_rejects_a_blank_text(string text)
    {
        Action act = () => LocalizedText.Single("ar", text);

        act.Should().Throw<ArgumentException>();
    }

    [Fact]
    public void Create_rejects_the_same_language_twice()
    {
        Action act = () => LocalizedText.Create(new[]
        {
            new KeyValuePair<string, string>("ar", "a"),
            new KeyValuePair<string, string>("AR", "b"),
        });

        act.Should().Throw<ArgumentException>();
    }

    [Fact]
    public void Equal_texts_are_equal_and_share_a_hash()
    {
        var a = LocalizedText.Bilingual("a", "b");
        var b = LocalizedText.Bilingual("a", "b");

        a.Equals(b).Should().BeTrue();
        a.GetHashCode().Should().Be(b.GetHashCode());
    }

    [Fact]
    public void Different_content_or_languages_are_not_equal()
    {
        LocalizedText.Single("ar", "a").Equals(LocalizedText.Single("en", "a")).Should().BeFalse();
        LocalizedText.Single("ar", "a").Equals(LocalizedText.Single("ar", "b")).Should().BeFalse();
        LocalizedText.Single("ar", "a").Equals(LocalizedText.Bilingual("a", "b")).Should().BeFalse();
        LocalizedText.Single("ar", "a").Equals(null).Should().BeFalse();
    }

    [Fact]
    public void Length_is_counted_in_code_points_not_utf16_units()
    {
        var text = LocalizedText.Single("en", Emoji + Emoji);

        text.LongestLength().Should().Be(2);
        LocalizedText.CountCodePoints(Emoji + Emoji).Should().Be(2);
    }

    [Fact]
    public void Longest_length_is_the_max_across_languages()
    {
        LocalizedText.Bilingual("ab", "abcd").LongestLength().Should().Be(4);
    }

    [Fact]
    public void ToDictionary_returns_a_copy_that_cannot_change_the_text()
    {
        var text = LocalizedText.Bilingual("a", "b");

        var copy = (Dictionary<string, string>)text.ToDictionary();
        copy["ar"] = "changed";

        text.Get("ar").Should().Be("a");
    }
}