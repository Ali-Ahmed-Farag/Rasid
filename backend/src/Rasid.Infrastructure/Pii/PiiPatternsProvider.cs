using System.Text;
using System.Text.Json;
using System.Text.RegularExpressions;
using Microsoft.Extensions.Options;
using Rasid.Application.Interfaces;
using Rasid.Application.Options;

namespace Rasid.Infrastructure.Pii;

/// <summary>
/// Loads patterns.json once (singleton), strictly (Q3). Every failure leaves IsLoaded=false with a
/// LoadError made of a pattern id and a category only: never regex text, never content (BD-93, D14).
/// The scrubber fails closed when IsLoaded is false (D13).
/// </summary>
public sealed class PiiPatternsProvider : IPiiPatternsProvider
{
    private static readonly string[] RequiredNormalization = { "digits_to_ascii", "strip_diacritics", "strip_tatweel", "strip_invisible_marks" };

    private static readonly HashSet<string> AllowedReplacements = new(StringComparer.Ordinal)
    {
        "[EMAIL]", "[PHONE]", "[ID]", "[ACCOUNT]", "[CARD]", "[ADDRESS]", "[TOKEN]", "[SECRET]",
    };

    private static readonly Regex IdFormat = new("^[A-Za-z0-9_.-]{1,64}$", RegexOptions.NonBacktracking | RegexOptions.CultureInvariant);

    public PiiPatternsProvider(IOptions<PiiOptions> options)
    {
        try
        {
            var (version, patterns) = Load(options.Value.PatternsPath);
            PatternsVersion = version;
            Patterns = patterns;
            IsLoaded = true;
        }
        catch (PiiPatternsLoadException ex)
        {
            LoadError = ex.Message;
        }
        catch (Exception)
        {
            LoadError = "unexpected_error";
        }
    }

    public bool IsLoaded { get; }

    public string? PatternsVersion { get; }

    /// <summary>Why loading failed (pattern id + category only), or null when loaded.</summary>
    public string? LoadError { get; }

    public IReadOnlyList<PiiPatternDefinition> Patterns { get; } = Array.Empty<PiiPatternDefinition>();

    private static (string Version, IReadOnlyList<PiiPatternDefinition> Patterns) Load(string? path)
    {
        if (string.IsNullOrWhiteSpace(path))
        {
            throw Fail("patterns_path_not_configured");
        }

        if (!File.Exists(path))
        {
            throw Fail("patterns_file_not_found");
        }

        var json = File.ReadAllText(path, Encoding.UTF8);

        JsonDocument document;
        try
        {
            document = JsonDocument.Parse(json);
        }
        catch (JsonException)
        {
            throw Fail("patterns_json_invalid");
        }

        using (document)
        {
            var root = document.RootElement;

            RequireExactKeys(root, new[] { "version", "normalization", "patterns" }, "schema_root_invalid");

            var versionElement = root.GetProperty("version");
            if (versionElement.ValueKind != JsonValueKind.String || string.IsNullOrWhiteSpace(versionElement.GetString()))
            {
                throw Fail("schema_version_invalid");
            }

            ValidateNormalization(root.GetProperty("normalization"));

            var patternsElement = root.GetProperty("patterns");
            if (patternsElement.ValueKind != JsonValueKind.Array || patternsElement.GetArrayLength() == 0)
            {
                throw Fail("schema_patterns_invalid");
            }

            var result = new List<PiiPatternDefinition>();
            var ids = new HashSet<string>(StringComparer.Ordinal);
            var index = 0;

            foreach (var element in patternsElement.EnumerateArray())
            {
                result.Add(BuildPattern(element, index, ids));
                index++;
            }

            return (versionElement.GetString()!, result);
        }
    }

    private static void ValidateNormalization(JsonElement element)
    {
        if (element.ValueKind != JsonValueKind.Array || element.GetArrayLength() != RequiredNormalization.Length)
        {
            throw Fail("schema_normalization_invalid");
        }

        var i = 0;
        foreach (var step in element.EnumerateArray())
        {
            if (step.ValueKind != JsonValueKind.String
                || !string.Equals(step.GetString(), RequiredNormalization[i], StringComparison.Ordinal))
            {
                throw Fail("schema_normalization_invalid");
            }

            i++;
        }
    }

    private static PiiPatternDefinition BuildPattern(JsonElement element, int index, HashSet<string> ids)
    {
        var idOk = TryGetValidId(element, out var id);
        var label = idOk ? $"pattern '{id}'" : $"pattern[{index}]";

        RequireExactKeys(element, new[] { "id", "regex", "replacement" }, $"{label}: schema_invalid");

        if (!idOk)
        {
            throw Fail($"{label}: id_invalid");
        }

        var regexElement = element.GetProperty("regex");
        var replacementElement = element.GetProperty("replacement");

        if (regexElement.ValueKind != JsonValueKind.String
            || string.IsNullOrEmpty(regexElement.GetString())
            || replacementElement.ValueKind != JsonValueKind.String)
        {
            throw Fail($"{label}: schema_invalid");
        }

        var replacement = replacementElement.GetString()!;
        if (!AllowedReplacements.Contains(replacement))
        {
            throw Fail($"{label}: replacement_not_allowed");
        }

        if (!ids.Add(id))
        {
            throw Fail($"{label}: duplicate_id");
        }

        var regexText = regexElement.GetString()!;

        var violation = PiiRegexDialect.FindViolation(regexText);
        if (violation is not null)
        {
            throw Fail($"{label}: {violation}");
        }

        Regex regex;
        try
        {
            regex = new Regex(regexText, RegexOptions.NonBacktracking | RegexOptions.CultureInvariant);
        }
        catch (NotSupportedException)
        {
            throw Fail($"{label}: regex_unsupported");
        }
        catch (ArgumentException)
        {
            throw Fail($"{label}: regex_invalid");
        }

        // BD-93: a pattern that can match the empty string breaks the span and offset-map rules.
        if (regex.Match(string.Empty).Success)
        {
            throw Fail($"{label}: zero_length");
        }

        return new PiiPatternDefinition(id, regex, replacement);
    }

    private static bool TryGetValidId(JsonElement element, out string id)
    {
        id = string.Empty;

        if (element.ValueKind != JsonValueKind.Object
            || !element.TryGetProperty("id", out var idElement)
            || idElement.ValueKind != JsonValueKind.String)
        {
            return false;
        }

        var value = idElement.GetString();
        if (value is null || !IdFormat.IsMatch(value))
        {
            return false;
        }

        id = value;
        return true;
    }

    private static void RequireExactKeys(JsonElement element, string[] keys, string failure)
    {
        if (element.ValueKind != JsonValueKind.Object)
        {
            throw Fail(failure);
        }

        var seen = new HashSet<string>(StringComparer.Ordinal);
        foreach (var property in element.EnumerateObject())
        {
            if (Array.IndexOf(keys, property.Name) < 0 || !seen.Add(property.Name))
            {
                throw Fail(failure);
            }
        }

        if (seen.Count != keys.Length)
        {
            throw Fail(failure);
        }
    }

    private static PiiPatternsLoadException Fail(string message) => new(message);

    private sealed class PiiPatternsLoadException : Exception
    {
        public PiiPatternsLoadException(string message)
            : base(message)
        {
        }
    }
}