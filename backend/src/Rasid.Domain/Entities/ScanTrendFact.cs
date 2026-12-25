using Rasid.Domain.Enums;

namespace Rasid.Domain.Entities;

/// <summary>One anonymous fact per completed scan. It is never updated.</summary>
public class ScanTrendFact
{
    public const int MaxDomainLength = 253;

    private ScanTrendFact()
    {
        // For EF Core.
    }

    public long Id { get; private set; }

    /// <summary>UTC date of CompletedAt.</summary>
    public DateOnly Day { get; private set; }

    public Category? Category { get; private set; }

    public Verdict Verdict { get; private set; }

    /// <summary>Registrable domain, punycode lowercase.</summary>
    public string? Domain { get; private set; }

    public static ScanTrendFact Create(DateTime completedAtUtc, Category? category, Verdict verdict, string? domain)
    {
        if (category is null && verdict != Verdict.Unsure)
        {
            throw new ArgumentException("Category can be null only when the verdict is Unsure.", nameof(category));
        }

        if (domain is { Length: 0 or > MaxDomainLength })
        {
            throw new ArgumentException($"Domain is 1 to {MaxDomainLength} characters or null.", nameof(domain));
        }

        return new ScanTrendFact
        {
            Day = DateOnly.FromDateTime(completedAtUtc),
            Category = category,
            Verdict = verdict,
            Domain = domain,
        };
    }
}
