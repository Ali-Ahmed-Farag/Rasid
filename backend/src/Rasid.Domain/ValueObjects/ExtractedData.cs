namespace Rasid.Domain.ValueObjects;

/// <summary>
/// اللي اتستخرج من المدخل (BD-26/BD-27): ادعاءات وروابط وأرقام تليفونات وكيانات، كنصوص عادية.
/// الحدود بالعدد بس؛ تطبيع الروابط وشيل التكرار مسؤولية rasid-ai (والـ validator في G3).
/// </summary>
public sealed class ExtractedData
{
    public const int MaxClaims = 5;

    public const int MaxLinks = 5;

    public const int MaxPhones = 5;

    public const int MaxEntities = 10;

    public static readonly ExtractedData Empty = new([], [], [], []);

    private ExtractedData(
        IReadOnlyList<string> claims,
        IReadOnlyList<string> links,
        IReadOnlyList<string> phones,
        IReadOnlyList<string> entities)
    {
        Claims = claims;
        Links = links;
        Phones = phones;
        Entities = entities;
    }

    public IReadOnlyList<string> Claims { get; }

    public IReadOnlyList<string> Links { get; }

    /// <summary>داخلي: بتتعرض لصاحب الفحص بس، وما بتروحش للـ LLM ولا اللوج (BD-35).</summary>
    public IReadOnlyList<string> Phones { get; }

    public IReadOnlyList<string> Entities { get; }

    public static ExtractedData Create(
        IEnumerable<string>? claims,
        IEnumerable<string>? links,
        IEnumerable<string>? phones,
        IEnumerable<string>? entities)
    {
        return new ExtractedData(
            Normalize(claims, MaxClaims, nameof(claims)),
            Normalize(links, MaxLinks, nameof(links)),
            Normalize(phones, MaxPhones, nameof(phones)),
            Normalize(entities, MaxEntities, nameof(entities)));
    }

    private static string[] Normalize(IEnumerable<string>? items, int max, string name)
    {
        if (items is null)
        {
            return [];
        }

        var list = items.ToArray();

        if (list.Length > max)
        {
            throw new ArgumentException($"At most {max} items are allowed.", name);
        }

        if (list.Any(string.IsNullOrWhiteSpace))
        {
            throw new ArgumentException("Items must not be empty.", name);
        }

        return list.Select(item => item.Trim()).ToArray();
    }
}