using System.Text.Json;
using System.Text.RegularExpressions;
using Rasid.Application.Options;
using Rasid.Infrastructure.Pii;

namespace Rasid.Infrastructure.Tests.Pii;

public class PiiPatternsProviderTests
{
    private static readonly string[] Steps = { "digits_to_ascii", "strip_diacritics", "strip_tatweel", "strip_invisible_marks" };

    private static PiiPatternsProvider LoadFromPath(string? path) =>
        new(Microsoft.Extensions.Options.Options.Create(new PiiOptions { PatternsPath = path ?? string.Empty }));

    private static PiiPatternsProvider LoadFromJson(string json)
    {
        var path = Path.Combine(Path.GetTempPath(), $"pii-{Guid.NewGuid():N}.json");
        File.WriteAllText(path, json);

        try
        {
            return LoadFromPath(path);
        }
        finally
        {
            File.Delete(path);
        }
    }

    private static Dictionary<string, object?> P(string id, string regex, string replacement = "[TOKEN]") =>
        new() { ["id"] = id, ["regex"] = regex, ["replacement"] = replacement };

    private static string Json(
        object? version = null,
        object? normalization = null,
        object? patterns = null,
        Dictionary<string, object?>? extraRoot = null)
    {
        var root = new Dictionary<string, object?>
        {
            ["version"] = version ?? "9.9.9",
            ["normalization"] = normalization ?? Steps,
            ["patterns"] = patterns ?? new[] { P("p_ok", "abc") },
        };

        if (extraRoot is not null)
        {
            foreach (var pair in extraRoot)
            {
                root[pair.Key] = pair.Value;
            }
        }

        return JsonSerializer.Serialize(root);
    }

    // ---------- DE's real file ----------

    [Fact]
    public void Real_patterns_file_loads()
    {
        var provider = LoadFromPath(PiiContractFiles.PatternsPath);

        provider.LoadError.Should().BeNull();
        provider.IsLoaded.Should().BeTrue();
        provider.PatternsVersion.Should().Be("1.3.0");
        provider.Patterns.Should().HaveCount(13);
        provider.Patterns.Select(p => p.Id).Should().OnlyHaveUniqueItems()
            .And.Contain(new[] { "email", "phone_eg_local", "token_labeled", "address_labeled" });
    }

    [Fact]
    public void Every_real_pattern_is_built_with_NonBacktracking()
    {
        var provider = LoadFromPath(PiiContractFiles.PatternsPath);

        provider.Patterns.Should().OnlyContain(p => p.Regex.Options.HasFlag(RegexOptions.NonBacktracking));
    }

    [Fact]
    public void Inline_case_insensitivity_works_for_latin_and_arabic_labels()
    {
        var provider = LoadFromPath(PiiContractFiles.PatternsPath);
        var token = provider.Patterns.Single(p => p.Id == "token_labeled").Regex;

        token.IsMatch("BEARER abc123XYZ9").Should().BeTrue();
        token.IsMatch("\u0631\u0645\u0632 abc123XYZ9").Should().BeTrue();
    }

    // ---------- not configured / missing / malformed ----------

    [Theory]
    [InlineData(null)]
    [InlineData("")]
    [InlineData("   ")]
    public void Unconfigured_path_leaves_the_provider_unloaded(string? path)
    {
        var provider = LoadFromPath(path);

        provider.IsLoaded.Should().BeFalse();
        provider.PatternsVersion.Should().BeNull();
        provider.Patterns.Should().BeEmpty();
        provider.LoadError.Should().Be("patterns_path_not_configured");
    }

    [Fact]
    public void Missing_file_leaves_the_provider_unloaded()
    {
        var provider = LoadFromPath(Path.Combine(Path.GetTempPath(), $"missing-{Guid.NewGuid():N}.json"));

        provider.IsLoaded.Should().BeFalse();
        provider.LoadError.Should().Be("patterns_file_not_found");
    }

    [Fact]
    public void Malformed_json_fails_without_echoing_the_content()
    {
        var provider = LoadFromJson("{ secret-looking-content ");

        provider.IsLoaded.Should().BeFalse();
        provider.LoadError.Should().Be("patterns_json_invalid");
    }

    // ---------- strict schema (Q3) ----------

    [Fact]
    public void Minimal_valid_file_loads()
    {
        var provider = LoadFromJson(Json());

        provider.IsLoaded.Should().BeTrue();
        provider.PatternsVersion.Should().Be("9.9.9");
    }

    [Fact]
    public void Unknown_root_key_is_rejected()
    {
        var provider = LoadFromJson(Json(extraRoot: new() { ["flags"] = "i" }));

        provider.IsLoaded.Should().BeFalse();
        provider.LoadError.Should().Be("schema_root_invalid");
    }

    [Fact]
    public void Non_string_version_is_rejected()
    {
        var provider = LoadFromJson(Json(version: 1));

        provider.LoadError.Should().Be("schema_version_invalid");
    }

    [Fact]
    public void Normalization_in_the_wrong_order_is_rejected()
    {
        var provider = LoadFromJson(Json(normalization: new[] { "strip_diacritics", "digits_to_ascii", "strip_tatweel", "strip_invisible_marks" }));

        provider.LoadError.Should().Be("schema_normalization_invalid");
    }

    [Fact]
    public void Normalization_without_strip_invisible_marks_is_rejected()
    {
        var provider = LoadFromJson(Json(normalization: new[] { "digits_to_ascii", "strip_diacritics", "strip_tatweel" }));

        provider.LoadError.Should().Be("schema_normalization_invalid");
    }

    [Fact]
    public void Normalization_with_an_extra_step_is_rejected()
    {
        var provider = LoadFromJson(Json(normalization: new[] { "digits_to_ascii", "strip_diacritics", "strip_tatweel", "strip_invisible_marks", "unify_alef_forms" }));

        provider.LoadError.Should().Be("schema_normalization_invalid");
    }

    [Fact]
    public void Empty_patterns_array_is_rejected()
    {
        var provider = LoadFromJson(Json(patterns: Array.Empty<object>()));

        provider.LoadError.Should().Be("schema_patterns_invalid");
    }

    [Fact]
    public void Flags_key_on_a_pattern_is_rejected()
    {
        var pattern = P("p_flags", "abc");
        pattern["flags"] = "i";

        var provider = LoadFromJson(Json(patterns: new[] { pattern }));

        provider.LoadError.Should().Be("pattern 'p_flags': schema_invalid");
    }

    [Fact]
    public void Duplicate_ids_are_rejected()
    {
        var provider = LoadFromJson(Json(patterns: new[] { P("p_dup", "abc"), P("p_dup", "xyz") }));

        provider.LoadError.Should().Be("pattern 'p_dup': duplicate_id");
    }

    [Fact]
    public void Replacement_outside_the_allow_list_is_rejected()
    {
        var provider = LoadFromJson(Json(patterns: new[] { P("p_rep", "abc", "[PHONE2]") }));

        provider.LoadError.Should().Be("pattern 'p_rep': replacement_not_allowed");
    }

    [Fact]
    public void Invalid_id_is_reported_by_index_and_never_echoed()
    {
        var provider = LoadFromJson(Json(patterns: new[] { P("bad id with spaces", "abc") }));

        provider.LoadError.Should().Be("pattern[0]: id_invalid");
        provider.LoadError.Should().NotContain("spaces");
    }

    // ---------- dialect (D14) ----------

    [Theory]
    [InlineData(@"a(?=b)", "lookaround")]
    [InlineData(@"a(?!b)", "lookaround")]
    [InlineData(@"(?<=a)b", "lookaround")]
    [InlineData(@"(?<!a)b", "lookaround")]
    [InlineData(@"(?<n>a)", "named_group")]
    [InlineData(@"(?P<n>a)", "named_group")]
    [InlineData(@"(a)\1", "backreference")]
    [InlineData(@"(?>a)", "atomic_group")]
    [InlineData(@"a*+", "possessive_quantifier")]
    [InlineData(@"a++", "possessive_quantifier")]
    [InlineData(@"a{2,3}+", "possessive_quantifier")]
    [InlineData(@"(?(1)a|b)", "conditional")]
    [InlineData(@"a\db", "shorthand_class")]
    [InlineData(@"a\sb", "shorthand_class")]
    [InlineData(@"a\wb", "shorthand_class")]
    [InlineData(@"[\d]x", "shorthand_class")]
    [InlineData(@"\p{L}x", "unicode_property")]
    [InlineData(@"\bword", "word_boundary")]
    [InlineData(@"abc$", "end_anchor")]
    [InlineData(@"abc\Z", "end_anchor")]
    [InlineData(@"(?s)abc", "inline_flag")]
    [InlineData(@"abc(?i)def", "inline_flag")]
    [InlineData(@"(?i:abc)", "inline_flag")]
    [InlineData(@"(?#note)abc", "comment_group")]
    public void Forbidden_constructs_fail_with_the_id_and_a_category_only(string regex, string category)
    {
        var provider = LoadFromJson(Json(patterns: new[] { P("p_bad", regex) }));

        provider.IsLoaded.Should().BeFalse();
        provider.LoadError.Should().Be($"pattern 'p_bad': {category}");
        provider.LoadError.Should().NotContain(regex);
    }

    [Theory]
    [InlineData(@"(?i)abc")]
    [InlineData(@"a+b*c?d{2,3}")]
    [InlineData(@"[a-z0-9._%+-]+@x")]
    [InlineData(@"\+[0-9]{2}")]
    [InlineData(@"(?:ab|cd)+e")]
    [InlineData(@"a+?b")]
    public void Allowed_constructs_load(string regex)
    {
        var provider = LoadFromJson(Json(patterns: new[] { P("p_ok", regex) }));

        provider.LoadError.Should().BeNull();
        provider.IsLoaded.Should().BeTrue();
    }

    [Fact]
    public void Invalid_regex_fails_with_the_id_only()
    {
        var provider = LoadFromJson(Json(patterns: new[] { P("p_broken", "(abc") }));

        provider.LoadError.Should().Be("pattern 'p_broken': regex_invalid");
        provider.LoadError.Should().NotContain("(abc");
    }

    // ---------- zero-length (BD-93) ----------

    [Theory]
    [InlineData("a*")]
    [InlineData("(?:abc)?")]
    [InlineData("x{0,3}")]
    public void Patterns_that_match_the_empty_string_fail_the_load(string regex)
    {
        var provider = LoadFromJson(Json(patterns: new[] { P("p_empty", regex) }));

        provider.IsLoaded.Should().BeFalse();
        provider.LoadError.Should().Be("pattern 'p_empty': zero_length");
    }
}
