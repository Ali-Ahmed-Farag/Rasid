using System.Text.RegularExpressions;

namespace Rasid.Infrastructure.Pii;

/// <summary>One compiled pattern from patterns.json (always built with RegexOptions.NonBacktracking).</summary>
public sealed record PiiPatternDefinition(string Id, Regex Regex, string Replacement);