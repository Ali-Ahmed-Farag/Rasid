namespace Rasid.Application.Common;

/// <summary>Helpers for text that already went through the scrubber.</summary>
public static class ScrubbedText
{
    private static readonly string[] Placeholders =
        ["[EMAIL]", "[PHONE]", "[ID]", "[ACCOUNT]", "[CARD]", "[ADDRESS]", "[TOKEN]", "[SECRET]"];

    /// <summary>Cuts at a code point limit without splitting a surrogate pair or a placeholder.</summary>
    public static string Limit(string text, int maxCodePoints)
    {
        var cut = 0;
        var count = 0;

        foreach (var rune in text.EnumerateRunes())
        {
            if (count == maxCodePoints)
            {
                break;
            }

            cut += rune.Utf16SequenceLength;
            count++;
        }

        return Cut(text, cut);
    }

    /// <summary>Same as <see cref="Limit"/> but the limit is in UTF-16 units, like a database column.</summary>
    public static string LimitUtf16(string text, int maxLength)
    {
        if (text.Length <= maxLength)
        {
            return text;
        }

        var cut = char.IsHighSurrogate(text[maxLength - 1]) ? maxLength - 1 : maxLength;

        return Cut(text, cut);
    }

    private static string Cut(string text, int cut)
    {
        if (cut == text.Length)
        {
            return text;
        }

        foreach (var placeholder in Placeholders)
        {
            for (var start = Math.Max(0, cut - placeholder.Length + 1); start < cut; start++)
            {
                if (text.AsSpan(start).StartsWith(placeholder, StringComparison.Ordinal))
                {
                    return text[..start];
                }
            }
        }

        return text[..cut];
    }
}
