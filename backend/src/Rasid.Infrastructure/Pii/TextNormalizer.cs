namespace Rasid.Infrastructure.Pii;

/// <summary>
/// Normalized text plus the mandatory offset map back to the original text.
/// <c>Origins[i]</c> is the original UTF-16 index of normalized char <c>i</c>.
/// The last cell equals the original length, so the map has Text.Length + 1 entries.
/// </summary>
public sealed class NormalizedText
{
    private readonly int[] _origins;

    internal NormalizedText(string text, int[] origins, int originalLength)
    {
        Text = text;
        _origins = origins;
        OriginalLength = originalLength;
    }

    public string Text { get; }

    public int OriginalLength { get; }

    public ReadOnlyMemory<int> Origins => _origins;

    /// <summary>
    /// Maps a normalized span [start, endExclusive) to the original text (BD-90, point 5):
    /// from the first matched char up to the last matched char + 1. Diacritics, tatweel and invisible marks
    /// inside the span are included, anything after the last matched char is left alone.
    /// Empty ranges are rejected (BD-93).
    /// </summary>
    public (int Start, int End) ToOriginalRange(int start, int endExclusive)
    {
        if (start < 0 || endExclusive > Text.Length || start >= endExclusive)
        {
            throw new ArgumentOutOfRangeException(nameof(start), "Invalid normalized range.");
        }

        return (_origins[start], _origins[endExclusive - 1] + 1);
    }
}

/// <summary>
/// Detection-only normalization, in this exact order: digits_to_ascii, strip_diacritics, strip_tatweel,
/// strip_invisible_marks. All steps are per-char (1:1 or delete), so one pass is equivalent to four.
/// Alef unification is NOT a normalization step: it lives inside the regexes as [اأإآ].
/// </summary>
public static class TextNormalizer
{
    public static NormalizedText Normalize(string text)
    {
        ArgumentNullException.ThrowIfNull(text);

        var chars = new char[text.Length];
        var origins = new int[text.Length + 1];
        var count = 0;

        for (var i = 0; i < text.Length; i++)
        {
            var c = text[i];

            if (IsStripped(c))
            {
                continue;
            }

            chars[count] = ToAsciiDigit(c);
            origins[count] = i;
            count++;
        }

        origins[count] = text.Length;
        Array.Resize(ref origins, count + 1);

        return new NormalizedText(new string(chars, 0, count), origins, text.Length);
    }

    // strip_diacritics: U+064B..U+0652 and U+0670. U+0653..U+0655 are kept (letter-forming marks).
    // strip_tatweel: U+0640.
    private static bool IsStripped(char c) =>
        (c >= '\u064B' && c <= '\u0652') || c == '\u0670' || c == '\u0640' || IsInvisibleMark(c);

    // strip_invisible_marks (BD-95): a closed list of 22 code points. Do not widen it to UnicodeCategory.Format.
    private static bool IsInvisibleMark(char c) =>
        c is '\u00AD' or '\u061C' or '\uFEFF'
            or (>= '\u200B' and <= '\u200F')
            or (>= '\u202A' and <= '\u202E')
            or (>= '\u2060' and <= '\u2064')
            or (>= '\u2066' and <= '\u2069');

    // digits_to_ascii: Arabic-Indic U+0660..U+0669 and Persian U+06F0..U+06F9 only (BD-92).
    private static char ToAsciiDigit(char c)
    {
        if (c >= '\u0660' && c <= '\u0669')
        {
            return (char)('0' + (c - '\u0660'));
        }

        if (c >= '\u06F0' && c <= '\u06F9')
        {
            return (char)('0' + (c - '\u06F0'));
        }

        return c;
    }
}