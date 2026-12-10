namespace Rasid.Domain.ValueObjects;

/// <summary>
/// نص بلغة واحدة أو أكتر (ar وen بس). بيستحمل الشكلين اللي ممكن يرجعوا من rasid-ai
/// (قرار D3): نص بلغتين، أو نص بلغة واحدة. القيمة ثابتة (immutable).
/// </summary>
public sealed class LocalizedText : IEquatable<LocalizedText>
{
    public const string Arabic = "ar";

    public const string English = "en";

    private static readonly string[] Supported = [Arabic, English];

    private readonly Dictionary<string, string> _values;

    private LocalizedText(Dictionary<string, string> values)
    {
        _values = values;
    }

    public static IReadOnlyList<string> SupportedLanguages => Supported;

    /// <summary>اللغات الموجودة بترتيب ثابت (ar ثم en).</summary>
    public IReadOnlyList<string> Languages => Supported.Where(_values.ContainsKey).ToArray();

    public bool IsBilingual => _values.Count == Supported.Length;

    public static LocalizedText Single(string language, string text) =>
        Create(new[] { new KeyValuePair<string, string>(language, text) });

    public static LocalizedText Bilingual(string arabic, string english) =>
        Create(new[]
        {
            new KeyValuePair<string, string>(Arabic, arabic),
            new KeyValuePair<string, string>(English, english),
        });

    /// <summary>المفاتيح بتتطبّع lowercase، والنصوص بتتقصّ من الفراغات. لازم نص واحد على الأقل.</summary>
    public static LocalizedText Create(IEnumerable<KeyValuePair<string, string>> values)
    {
        ArgumentNullException.ThrowIfNull(values);

        var map = new Dictionary<string, string>(StringComparer.Ordinal);

        foreach (var (rawLanguage, rawText) in values)
        {
            var language = NormalizeLanguage(rawLanguage)
                ?? throw new ArgumentException($"Unsupported language '{rawLanguage}'. Supported: ar, en.", nameof(values));

            if (string.IsNullOrWhiteSpace(rawText))
            {
                throw new ArgumentException($"The '{language}' text must not be empty.", nameof(values));
            }

            if (!map.TryAdd(language, rawText.Trim()))
            {
                throw new ArgumentException($"Language '{language}' appears more than once.", nameof(values));
            }
        }

        if (map.Count == 0)
        {
            throw new ArgumentException("At least one language text is required.", nameof(values));
        }

        return new LocalizedText(map);
    }

    public bool Has(string language) =>
        NormalizeLanguage(language) is { } normalized && _values.ContainsKey(normalized);

    /// <summary>نص اللغة المطلوبة بالظبط، أو null لو مش موجودة.</summary>
    public string? Get(string language) =>
        NormalizeLanguage(language) is { } normalized && _values.TryGetValue(normalized, out var text) ? text : null;

    /// <summary>
    /// النص بلغة الطلب (en-US = en). لو مش موجودة أو اللغة مش مدعومة: العربي أولًا (الافتراضي)،
    /// وبعده الإنجليزي. بيرجّع دايمًا نص لأن في لغة واحدة على الأقل.
    /// </summary>
    public string Resolve(string? requestedLanguage)
    {
        if (NormalizeLanguage(requestedLanguage) is { } requested && _values.TryGetValue(requested, out var exact))
        {
            return exact;
        }

        foreach (var language in Supported)
        {
            if (_values.TryGetValue(language, out var text))
            {
                return text;
            }
        }

        throw new InvalidOperationException("LocalizedText has no language entry.");
    }

    /// <summary>أطول نص بين اللغات، بعدد الـ Unicode code points (BD-27).</summary>
    public int LongestLength() => _values.Values.Max(CountCodePoints);

    public IReadOnlyDictionary<string, string> ToDictionary() => new Dictionary<string, string>(_values);

    /// <summary>"en-US" و"EN" بيبقوا "en". أي لغة تانية أو فاضي = null.</summary>
    public static string? NormalizeLanguage(string? language)
    {
        if (string.IsNullOrWhiteSpace(language))
        {
            return null;
        }

        var tag = language.Trim();
        var dash = tag.IndexOf('-');
        var primary = (dash >= 0 ? tag[..dash] : tag).ToLowerInvariant();

        return Array.IndexOf(Supported, primary) >= 0 ? primary : null;
    }

    public static int CountCodePoints(string text)
    {
        var count = 0;

        foreach (var _ in text.EnumerateRunes())
        {
            count++;
        }

        return count;
    }

    public bool Equals(LocalizedText? other)
    {
        if (other is null || other._values.Count != _values.Count)
        {
            return false;
        }

        foreach (var (language, text) in _values)
        {
            if (!other._values.TryGetValue(language, out var otherText) || !string.Equals(text, otherText, StringComparison.Ordinal))
            {
                return false;
            }
        }

        return true;
    }

    public override bool Equals(object? obj) => Equals(obj as LocalizedText);

    public override int GetHashCode()
    {
        var hash = new HashCode();

        foreach (var language in Supported)
        {
            if (_values.TryGetValue(language, out var text))
            {
                hash.Add(language);
                hash.Add(text, StringComparer.Ordinal);
            }
        }

        return hash.ToHashCode();
    }

    public override string ToString() => Resolve(Arabic);
}