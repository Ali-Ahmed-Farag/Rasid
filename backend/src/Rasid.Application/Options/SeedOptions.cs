namespace Rasid.Application.Options;

/// <summary>
/// حسابات البداية للتطوير والعرض بس (BD-75). مش بتتنفذ في Production.
/// ما فيش كلمات سر في الكود: كلها من البيئة.
/// </summary>
public sealed class SeedOptions
{
    public const string SectionName = "Seed";

    public string? AdminEmail { get; set; }

    public string? AdminPassword { get; set; }

    /// <summary>كلمة سر حسابات التطوير (User وReviewer). لو فاضية بيتخطّوا. Development فقط.</summary>
    public string? DevPassword { get; set; }
}
