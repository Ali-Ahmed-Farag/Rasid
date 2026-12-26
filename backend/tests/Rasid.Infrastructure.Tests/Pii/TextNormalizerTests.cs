using Rasid.Infrastructure.Pii;

namespace Rasid.Infrastructure.Tests.Pii;

public class TextNormalizerTests
{
    [Fact]
    public void Empty_text_gives_empty_text_and_a_single_origin_cell()
    {
        var n = TextNormalizer.Normalize(string.Empty);

        n.Text.Should().BeEmpty();
        n.Origins.ToArray().Should().Equal(0);
    }

    [Fact]
    public void Null_text_throws()
    {
        var act = () => TextNormalizer.Normalize(null!);

        act.Should().Throw<ArgumentNullException>();
    }

    [Fact]
    public void Plain_text_is_unchanged_and_the_map_is_identity()
    {
        var n = TextNormalizer.Normalize("abc 123");

        n.Text.Should().Be("abc 123");
        n.Origins.ToArray().Should().Equal(0, 1, 2, 3, 4, 5, 6, 7);
    }

    [Fact]
    public void Arabic_indic_digits_become_ascii()
    {
        var n = TextNormalizer.Normalize("\u0660\u0661\u0662\u0663\u0664\u0665\u0666\u0667\u0668\u0669");

        n.Text.Should().Be("0123456789");
    }

    [Fact]
    public void Persian_digits_become_ascii()
    {
        var n = TextNormalizer.Normalize("\u06F0\u06F1\u06F2\u06F3\u06F4\u06F5\u06F6\u06F7\u06F8\u06F9");

        n.Text.Should().Be("0123456789");
    }

    [Fact]
    public void Devanagari_digits_are_left_alone_known_gap()
    {
        var input = "\u0966\u0967\u0968\u096F";

        TextNormalizer.Normalize(input).Text.Should().Be(input);
    }

    [Fact]
    public void Diacritics_are_stripped_and_the_map_skips_them()
    {
        // a, fatha, b, sukun, c
        var n = TextNormalizer.Normalize("a\u064Eb\u0652c");

        n.Text.Should().Be("abc");
        n.Origins.ToArray().Should().Equal(0, 2, 4, 5);
    }

    [Theory]
    [InlineData('\u064B')]
    [InlineData('\u0650')]
    [InlineData('\u0651')]
    [InlineData('\u0652')]
    [InlineData('\u0670')]
    public void Every_diacritic_in_the_contract_is_stripped(char mark)
    {
        TextNormalizer.Normalize("a" + mark + "b").Text.Should().Be("ab");
    }

    [Theory]
    [InlineData('\u0653')]
    [InlineData('\u0654')]
    [InlineData('\u0655')]
    public void Letter_forming_marks_are_kept(char mark)
    {
        var input = "a" + mark + "b";

        TextNormalizer.Normalize(input).Text.Should().Be(input);
    }

    [Fact]
    public void Tatweel_is_stripped()
    {
        var n = TextNormalizer.Normalize("a\u0640\u0640b");

        n.Text.Should().Be("ab");
        n.Origins.ToArray().Should().Equal(0, 3, 4);
    }

    [Fact]
    public void Exactly_the_22_bd95_code_points_are_invisible_marks()
    {
        var expected = new[] { 0x00AD, 0x061C, 0xFEFF }
            .Concat(Enumerable.Range(0x200B, 5))
            .Concat(Enumerable.Range(0x202A, 5))
            .Concat(Enumerable.Range(0x2060, 5))
            .Concat(Enumerable.Range(0x2066, 4))
            .Select(code => (char)code)
            .ToArray();

        expected.Should().HaveCount(22);

        foreach (var mark in expected)
        {
            TextNormalizer.Normalize("a" + mark + "b").Text.Should().Be("ab", "U+{0:X4} is in the list", (int)mark);
        }
    }

    [Theory]
    [InlineData('\u200A')]
    [InlineData('\u2010')]
    [InlineData('\u2029')]
    [InlineData('\u202F')]
    [InlineData('\u2065')]
    [InlineData('\u206A')]
    public void Neighbours_of_the_bd95_ranges_are_kept(char c)
    {
        var input = "a" + c + "b";

        TextNormalizer.Normalize(input).Text.Should().Be(input);
    }

    [Fact]
    public void Invisible_marks_are_skipped_by_the_offset_map()
    {
        var n = TextNormalizer.Normalize("\u200Fa\u200Eb\u200F");

        n.Text.Should().Be("ab");
        n.Origins.ToArray().Should().Equal(1, 3, 5);
        n.ToOriginalRange(0, 2).Should().Be((1, 4));
    }

    [Fact]
    public void Digits_diacritics_and_tatweel_together()
    {
        // digit, digit, sukun, tatweel, digit
        var n = TextNormalizer.Normalize("\u0660\u0661\u0652\u0640\u0662");

        n.Text.Should().Be("012");
        n.Origins.ToArray().Should().Equal(0, 1, 4, 5);
    }

    [Fact]
    public void Surrogate_pairs_pass_through_char_by_char()
    {
        var n = TextNormalizer.Normalize("\uD83D\uDE00\u0660");

        n.Text.Should().Be("\uD83D\uDE000");
        n.Origins.ToArray().Should().Equal(0, 1, 2, 3);
    }

    [Fact]
    public void Range_mapping_removes_marks_inside_the_span()
    {
        // original: a b fatha c d  -> normalized: abcd
        var n = TextNormalizer.Normalize("ab\u064Ecd");

        var (start, end) = n.ToOriginalRange(1, 3);

        start.Should().Be(1);
        end.Should().Be(4);
    }

    [Fact]
    public void Range_mapping_keeps_marks_after_the_last_matched_char()
    {
        var n = TextNormalizer.Normalize("ab\u064Ecd");

        var (start, end) = n.ToOriginalRange(0, 2);

        start.Should().Be(0);
        end.Should().Be(2);
    }

    [Fact]
    public void Range_covering_the_whole_text_maps_to_the_whole_original()
    {
        var n = TextNormalizer.Normalize("\u0660\u0652\u0661");

        var (start, end) = n.ToOriginalRange(0, n.Text.Length);

        start.Should().Be(0);
        end.Should().Be(3);
    }

    [Theory]
    [InlineData(-1, 2)]
    [InlineData(0, 0)]
    [InlineData(2, 1)]
    [InlineData(0, 99)]
    public void Invalid_ranges_throw(int start, int end)
    {
        var n = TextNormalizer.Normalize("abcd");

        var act = () => n.ToOriginalRange(start, end);

        act.Should().Throw<ArgumentOutOfRangeException>();
    }

    [Fact]
    public void Map_invariants_hold_for_random_mixed_input()
    {
        char[] pool =
        {
            'a', 'b', ' ', '\n', '0', '9', '\u0627', '\u0628',
            '\u064E', '\u0652', '\u0670', '\u0640', '\u0653',
            '\u0660', '\u0669', '\u06F0', '\u06F9', '\u0966',
            '\uD83D', '\uDE00',
        };
        var random = new Random(12345);

        for (var round = 0; round < 500; round++)
        {
            var length = random.Next(0, 60);
            var chars = new char[length];
            for (var i = 0; i < length; i++)
            {
                chars[i] = pool[random.Next(pool.Length)];
            }

            var input = new string(chars);
            var n = TextNormalizer.Normalize(input);
            var origins = n.Origins.ToArray();

            origins.Length.Should().Be(n.Text.Length + 1);
            origins[^1].Should().Be(input.Length);
            n.OriginalLength.Should().Be(input.Length);

            for (var i = 0; i < n.Text.Length; i++)
            {
                origins[i].Should().BeInRange(0, input.Length - 1);
                if (i > 0)
                {
                    origins[i].Should().BeGreaterThan(origins[i - 1]);
                }
            }
        }
    }
}