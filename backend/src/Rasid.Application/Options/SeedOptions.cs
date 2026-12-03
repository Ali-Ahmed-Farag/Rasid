namespace Rasid.Application.Options;

/// <summary>أول Admin للتطوير والعرض بس (BD-75). مش بيشتغل في Production.</summary>
public sealed class SeedOptions
{
    public const string SectionName = "Seed";

    public string? AdminEmail { get; set; }

    public string? AdminPassword { get; set; }
}
