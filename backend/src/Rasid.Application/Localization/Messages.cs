using System.Collections;
using System.Globalization;
using System.Resources;

namespace Rasid.Application.Localization;

/// <summary>اللغات المدعومة (D1): العربي هو الافتراضي، والإنجليزي بديل. أي لغة تانية ترجع للعربي.</summary>
public static class Languages
{
    public const string Arabic = "ar";

    public const string English = "en";

    public const string Default = Arabic;

    public static IReadOnlyList<string> Supported { get; } = [Arabic, English];
}

/// <summary>
/// النصوص الثابتة المترجمة (D2) من ملفات الموارد Resources/Messages*.resx. اللغة من
/// CultureInfo.CurrentUICulture (الـ Api بيظبطها لكل request من هيدر Accept-Language).
/// الـ code ما بيتترجمش أبدًا، المترجَم هو الـ message بس.
/// </summary>
public static class Messages
{
    private static readonly ResourceManager Manager =
        new("Rasid.Application.Resources.Messages", typeof(Messages).Assembly);

    /// <summary>النص بلغة الـ request الحالي. مفتاح ناقص بيرجّع المفتاح نفسه (ما بنكسرش الرد)، واختبار بيمسك الناقص.</summary>
    public static string Get(string key) => Get(key, CultureInfo.CurrentUICulture);

    public static string Get(string key, CultureInfo culture) => Manager.GetString(key, culture) ?? key;

    /// <summary>نص فيه placeholders ({0}...). الأرقام بتتكتب Invariant عشان تفضل أرقام لاتينية.</summary>
    public static string Format(string key, params object[] args) =>
        string.Format(CultureInfo.InvariantCulture, Get(key), args);

    /// <summary>
    /// نصوص لغة واحدة بالظبط (من غير parents): CultureInfo.InvariantCulture = العربي (neutral)،
    /// وnew CultureInfo("en") = الإنجليزي. للاختبارات.
    /// </summary>
    public static IReadOnlyDictionary<string, string> Entries(CultureInfo culture)
    {
        var result = new Dictionary<string, string>(StringComparer.Ordinal);
        var set = Manager.GetResourceSet(culture, createIfNotExists: true, tryParents: false);

        if (set is null)
        {
            return result;
        }

        foreach (DictionaryEntry entry in set)
        {
            if (entry.Key is string key && entry.Value is string value)
            {
                result[key] = value;
            }
        }

        return result;
    }
}