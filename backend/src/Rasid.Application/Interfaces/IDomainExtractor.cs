namespace Rasid.Application.Interfaces;

/// <summary>Reduces a link to its registrable domain (BD-52).</summary>
public interface IDomainExtractor
{
    /// <summary>Punycode, lowercase, or null when the link has no registrable domain (D24).</summary>
    string? ExtractRegistrableDomain(string? link);
}
