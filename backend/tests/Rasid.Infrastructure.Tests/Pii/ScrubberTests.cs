using System.Diagnostics;
using System.Text.Json;
using Rasid.Application.Common.Exceptions;
using Rasid.Application.Options;
using Rasid.Infrastructure.Pii;

namespace Rasid.Infrastructure.Tests.Pii;

public class ScrubberTests
{
    private static readonly string[] Steps = { "digits_to_ascii", "strip_diacritics", "strip_tatweel", "strip_invisible_marks" };

    private static PiiPatternsProvider ProviderFromPath(string path) =>
        new(Microsoft.Extensions.Options.Options.Create(new PiiOptions { PatternsPath = path }));

    private static Scrubber RealScrubber() => new(ProviderFromPath(PiiContractFiles.PatternsPath));

    private static Scrubber ScrubberFor(params (string Id, string Regex, string Replacement)[] patterns)
    {
        var json = JsonSerializer.Serialize(new Dictionary<string, object?>
        {
            ["version"] = "test-1",
            ["normalization"] = Steps,
            ["patterns"] = patterns.Select(p => new Dictionary<string, object?>
            {
                ["id"] = p.Id,
                ["regex"] = p.Regex,
                ["replacement"] = p.Replacement,
            }).ToArray(),
        });

        var path = Path.Combine(Path.GetTempPath(), $"scrub-{Guid.NewGuid():N}.json");
        File.WriteAllText(path, json);

        try
        {
            var provider = ProviderFromPath(path);
            provider.LoadError.Should().BeNull();
            return new Scrubber(provider);
        }
        finally
        {
            File.Delete(path);
        }
    }

    // ---------- DE's cases.json, run in place (Q7 a) ----------

    public static IEnumerable<object[]> CaseIds()
    {
        using var document = JsonDocument.Parse(File.ReadAllText(PiiContractFiles.CasesPath));

        return document.RootElement.EnumerateArray()
            .Select(e => new object[] { e.GetProperty("id").GetString()! })
            .ToList();
    }

    [Theory]
    [MemberData(nameof(CaseIds))]
    public void Shared_case_matches_expected_output(string id)
    {
        using var document = JsonDocument.Parse(File.ReadAllText(PiiContractFiles.CasesPath));
        var item = document.RootElement.EnumerateArray().Single(e => e.GetProperty("id").GetString() == id);

        var scrubber = RealScrubber();
        var input = item.GetProperty("input").GetString()!;

        if (item.TryGetProperty("expectFailure", out var flag) && flag.GetBoolean())
        {
            var act = () => scrubber.Scrub(input);

            act.Should().Throw<ScrubFailedException>("case {0}", id).Which.PatternId.Should().NotBeNull();
            return;
        }

        var result = scrubber.Scrub(input);

        result.Text.Should().Be(item.GetProperty("expected").GetString(), "case {0}", id);
        result.PatternsVersion.Should().Be("1.3.0");
    }

    [Fact]
    public void Shared_cases_file_is_not_empty()
    {
        CaseIds().Should().NotBeEmpty();
    }

    // ---------- phone numeric-fragment guard (DS-15, BD-96) ----------

    [Theory]
    [InlineData("29901011234567")] // prefix fragment
    [InlineData("010123456789")] // suffix fragment
    [InlineData("\u0662\u0669\u0669\u0660\u0661\u0660\u0661\u0661\u0662\u0663\u0664\u0665\u0666\u0667")] // Arabic digits
    [InlineData("299\u200b01011234567")] // invisible mark does not hide the prefix
    [InlineData("01012345678 and 29901011234567")] // a valid phone does not excuse a later fragment
    public void Phone_match_inside_a_longer_number_fails_closed(string input)
    {
        var scrubber = RealScrubber();

        var act = () => scrubber.Scrub(input);

        var thrown = act.Should().Throw<ScrubFailedException>().Which;
        thrown.PatternId.Should().Be("phone_eg_local");
        thrown.Message.Should().NotContain("0101");
        thrown.InnerException.Should().BeNull();
    }

    [Theory]
    [InlineData("01012345678", "[PHONE]")]
    [InlineData("0101234567801012345678", "[PHONE][PHONE]")]
    [InlineData("call 01012345678.", "call [PHONE].")]
    [InlineData("national id 29901011234567", "[ID]")] // labeled match covers the phone-like tail
    public void Complete_phones_and_covering_labels_are_still_redacted(string input, string expected)
    {
        RealScrubber().Scrub(input).Text.Should().Be(expected);
    }

    // ---------- overlap policy (BD-90 / D15) ----------

    private const string Alphabet = "abcdefghijklmnopqrstuvwxy";

    [Fact]
    public void Partial_overlap_merges_into_one_span_with_the_first_placeholder()
    {
        var scrubber = ScrubberFor(("a", "abcdefghij", "[PHONE]"), ("b", "fghijklmno", "[ACCOUNT]"));

        scrubber.Scrub(Alphabet[..15]).Text.Should().Be("[PHONE]");
    }

    [Fact]
    public void Same_start_prefers_the_longer_match()
    {
        var scrubber = ScrubberFor(("a", "abcdefghij", "[PHONE]"), ("b", "abcdefghijklmno", "[ACCOUNT]"));

        scrubber.Scrub(Alphabet[..15]).Text.Should().Be("[ACCOUNT]");
    }

    [Fact]
    public void Full_tie_uses_file_order()
    {
        ScrubberFor(("a", "abcdefghij", "[PHONE]"), ("b", "abcdefghij", "[ACCOUNT]"))
            .Scrub(Alphabet[..10]).Text.Should().Be("[PHONE]");

        ScrubberFor(("b", "abcdefghij", "[ACCOUNT]"), ("a", "abcdefghij", "[PHONE]"))
            .Scrub(Alphabet[..10]).Text.Should().Be("[ACCOUNT]");
    }

    [Fact]
    public void Chain_of_overlaps_is_one_span_with_the_first_placeholder()
    {
        var scrubber = ScrubberFor(
            ("a", "abcdefghij", "[PHONE]"),
            ("b", "ijklmnopqrst", "[ACCOUNT]"),
            ("c", "stuvwxy", "[TOKEN]"));

        scrubber.Scrub(Alphabet).Text.Should().Be("[PHONE]");
    }

    [Fact]
    public void Contained_match_is_absorbed()
    {
        var scrubber = ScrubberFor(("a", "abcdefghijklmnopqrst", "[EMAIL]"), ("b", "fghij", "[PHONE]"));

        scrubber.Scrub(Alphabet[..20]).Text.Should().Be("[EMAIL]");
    }

    [Fact]
    public void Adjacent_matches_stay_separate()
    {
        var scrubber = ScrubberFor(("a", "abcdefghij", "[PHONE]"), ("b", "klmno", "[ACCOUNT]"));

        scrubber.Scrub(Alphabet[..15]).Text.Should().Be("[PHONE][ACCOUNT]");
    }

    // ---------- original text and span edges (BD-90 point 5) ----------

    [Fact]
    public void Diacritics_inside_the_span_are_removed_with_it()
    {
        var scrubber = ScrubberFor(("d", "[0-9]{3}", "[PHONE]"));

        scrubber.Scrub("1\u064E2\u06523").Text.Should().Be("[PHONE]");
    }

    [Fact]
    public void Diacritics_after_the_last_matched_char_and_before_the_first_are_kept()
    {
        var scrubber = ScrubberFor(("d", "[0-9]{3}", "[PHONE]"));

        scrubber.Scrub("123\u064E").Text.Should().Be("[PHONE]\u064E");
        scrubber.Scrub("\u064E123").Text.Should().Be("\u064E[PHONE]");
    }

    [Fact]
    public void Text_outside_matches_is_never_normalized()
    {
        var scrubber = ScrubberFor(("d", "[0-9]{3}", "[PHONE]"));

        scrubber.Scrub("\u0660 \u0640x\u00a0\uD83D\uDE00 123 \u0661").Text
            .Should().Be("\u0660 \u0640x\u00a0\uD83D\uDE00 [PHONE] \u0661");
    }

    [Fact]
    public void Match_at_the_very_start_and_end_works()
    {
        var scrubber = ScrubberFor(("d", "[0-9]{3}", "[PHONE]"));

        scrubber.Scrub("123").Text.Should().Be("[PHONE]");
        scrubber.Scrub("123 x 456").Text.Should().Be("[PHONE] x [PHONE]");
    }

    [Fact]
    public void Empty_text_returns_empty_text_with_the_version()
    {
        var result = ScrubberFor(("d", "[0-9]{3}", "[PHONE]")).Scrub(string.Empty);

        result.Text.Should().BeEmpty();
        result.PatternsVersion.Should().Be("test-1");
    }

    [Fact]
    public void Null_text_throws()
    {
        var act = () => ScrubberFor(("d", "[0-9]{3}", "[PHONE]")).Scrub(null!);

        act.Should().Throw<ArgumentNullException>();
    }

    // ---------- fail-closed ----------

    [Fact]
    public void Unloaded_provider_fails_closed_without_returning_text()
    {
        var provider = ProviderFromPath(string.Empty);
        var scrubber = new Scrubber(provider);

        var act = () => scrubber.Scrub("anything 01012345678");

        act.Should().Throw<ScrubFailedException>();
    }

    [Fact]
    public void Zero_length_match_at_runtime_fails_closed_and_leaks_nothing()
    {
        var empty = new PiiPatternDefinition(
            "p_empty",
            new System.Text.RegularExpressions.Regex("a*", System.Text.RegularExpressions.RegexOptions.NonBacktracking),
            "[TOKEN]");
        var scrubber = new Scrubber("test-1", new[] { empty });

        var act = () => scrubber.Scrub("xyz secret-text");

        var thrown = act.Should().Throw<ScrubFailedException>().Which;
        thrown.Message.Should().NotContain("secret-text");
        thrown.InnerException.Should().BeNull();
    }

    // ---------- address runs to the end of the line (v1.1.0) ----------

    [Fact]
    public void Long_astral_address_is_fully_redacted()
    {
        var input = "address: " + string.Concat(Enumerable.Repeat("\uD83D\uDE00", 40));

        RealScrubber().Scrub(input).Text.Should().Be("[ADDRESS]");
    }

    // ---------- ReDoS / size ----------

    [Fact]
    public void Adversarial_inputs_finish_quickly()
    {
        var scrubber = RealScrubber();
        var inputs = new[]
        {
            new string('a', 10_000),
            new string('a', 5_000) + "@",
            "token" + new string(' ', 10_000),
            new string('0', 10_000),
            string.Concat(Enumerable.Repeat("0101 ", 2_000)),
            "address" + new string(':', 10_000),
        };

        foreach (var input in inputs)
        {
            var watch = Stopwatch.StartNew();
            try
            {
                _ = scrubber.Scrub(input);
            }
            catch (ScrubFailedException ex) when (ex.PatternId is not null)
            {
                // Digit floods are rejected by the phone numeric-fragment guard (BD-96). Only speed matters here.
            }

            watch.Elapsed.Should().BeLessThan(TimeSpan.FromSeconds(5));
        }
    }

    [Fact]
    public void Digit_floods_fail_closed_under_the_phone_guard()
    {
        var scrubber = RealScrubber();

        var zeros = () => scrubber.Scrub(new string('0', 10_000));
        var repeated = () => scrubber.Scrub(string.Concat(Enumerable.Repeat("0101 ", 2_000)));

        zeros.Should().Throw<ScrubFailedException>().Which.PatternId.Should().Be("phone_intl_00");
        repeated.Should().Throw<ScrubFailedException>().Which.PatternId.Should().Be("phone_eg_local");
    }

    [Fact]
    public void Max_report_size_input_finishes_quickly()
    {
        var input = string.Concat(Enumerable.Repeat("mail a@b.com call 01012345678. ", 140))[..4000];

        var watch = Stopwatch.StartNew();
        var result = RealScrubber().Scrub(input);

        watch.Elapsed.Should().BeLessThan(TimeSpan.FromSeconds(5));
        result.Text.Should().Contain("[EMAIL]").And.Contain("[PHONE]");
    }
}
