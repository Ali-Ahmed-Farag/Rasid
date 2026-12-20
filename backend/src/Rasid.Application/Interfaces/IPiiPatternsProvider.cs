namespace Rasid.Application.Interfaces;

/// <summary>
/// Exposes the state of the loaded PII patterns without depending on any regex type.
/// The compiled patterns themselves live in Infrastructure.
/// </summary>
public interface IPiiPatternsProvider
{
    /// <summary>True when patterns.json was found, validated and compiled.</summary>
    bool IsLoaded { get; }

    /// <summary>The loaded "version" field, or null when nothing is loaded.</summary>
    string? PatternsVersion { get; }
}