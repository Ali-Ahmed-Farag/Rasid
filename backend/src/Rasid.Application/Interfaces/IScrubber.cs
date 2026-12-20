namespace Rasid.Application.Interfaces;

/// <param name="Text">The scrubbed text. Characters outside the redacted spans are preserved verbatim.</param>
/// <param name="PatternsVersion">The version of patterns.json that produced the result.</param>
public sealed record ScrubResult(string Text, string PatternsVersion);

/// <summary>
/// Mandatory PII scrubbing. Fail-closed: any failure throws <c>ScrubFailedException</c>
/// and a partial result is never returned. Neither the input nor the output may be logged.
/// </summary>
public interface IScrubber
{
    ScrubResult Scrub(string text);
}