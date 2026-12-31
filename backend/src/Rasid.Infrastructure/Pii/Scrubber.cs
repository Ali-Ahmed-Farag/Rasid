using System.Text;
using Rasid.Application.Common.Exceptions;
using Rasid.Application.Interfaces;

namespace Rasid.Infrastructure.Pii;

/// <summary>
/// Mandatory PII scrub (BD-90, BD-93, Partial Redaction Guard, BD-96 phone numeric-fragment guard). Detection runs on the normalized text
/// (UTF-16 units); replacement runs on the ORIGINAL text through the offset map. Fail-closed: any failure
/// throws ScrubFailedException and a partial result is never returned. Nothing here logs.
/// </summary>
public sealed class Scrubber : IScrubber
{
    // Fixed scope (approved 2026-12-20). Exempt: address_labeled, email, phone_*, token_jwt.
    private static readonly HashSet<string> GuardedPatternIds = new(StringComparer.Ordinal)
    {
        "token_labeled",
        "password_labeled",
        "session_labeled",
        "secret_labeled",
        "id_labeled",
        "account_labeled",
        "card_labeled",
    };

    // space, tab, NBSP, LF, CR, Arabic comma, . ; : ! Arabic question mark , ?
    private const string Delimiters = " \t\u00a0\n\r\u060C.;:!\u061F,?";

    private readonly PiiPatternsProvider? _provider;
    private readonly string? _version;
    private readonly IReadOnlyList<PiiPatternDefinition>? _patterns;

    public Scrubber(PiiPatternsProvider provider)
    {
        _provider = provider ?? throw new ArgumentNullException(nameof(provider));
    }

    /// <summary>Direct construction from already-compiled patterns (used by tests).</summary>
    public Scrubber(string patternsVersion, IReadOnlyList<PiiPatternDefinition> patterns)
    {
        _version = patternsVersion ?? throw new ArgumentNullException(nameof(patternsVersion));
        _patterns = patterns ?? throw new ArgumentNullException(nameof(patterns));
    }

    public ScrubResult Scrub(string text)
    {
        ArgumentNullException.ThrowIfNull(text);

        try
        {
            return ScrubCore(text);
        }
        catch (ScrubFailedException)
        {
            throw;
        }
        catch (Exception)
        {
            // The inner exception is dropped on purpose: it must never carry content anywhere.
            throw new ScrubFailedException();
        }
    }

    private ScrubResult ScrubCore(string text)
    {
        IReadOnlyList<PiiPatternDefinition> patterns;
        string version;

        if (_provider is not null)
        {
            if (!_provider.IsLoaded || _provider.PatternsVersion is null)
            {
                throw new ScrubFailedException();
            }

            patterns = _provider.Patterns;
            version = _provider.PatternsVersion;
        }
        else
        {
            patterns = _patterns!;
            version = _version!;
        }

        var normalized = TextNormalizer.Normalize(text);
        var hits = new List<Hit>();

        for (var order = 0; order < patterns.Count; order++)
        {
            var id = patterns[order].Id;
            var guardId = GuardedPatternIds.Contains(id) ? id : null;
            var phoneId = id.StartsWith("phone_", StringComparison.Ordinal) ? id : null;

            foreach (System.Text.RegularExpressions.Match match in patterns[order].Regex.Matches(normalized.Text))
            {
                if (match.Length == 0)
                {
                    throw ScrubFailedException.ForPattern(id);
                }

                hits.Add(new Hit(match.Index, match.Index + match.Length, order, patterns[order].Replacement, guardId, phoneId));
            }
        }

        // BD-90: start ascending, then length descending, then pattern order in the file.
        hits.Sort(static (a, b) =>
        {
            var byStart = a.Start.CompareTo(b.Start);
            if (byStart != 0)
            {
                return byStart;
            }

            var byLength = b.End.CompareTo(a.End);
            return byLength != 0 ? byLength : a.Order.CompareTo(b.Order);
        });

        var spans = Merge(hits);

        // Runs over all merged spans first, like the Python reference: it needs every phone span at once.
        CheckPhoneNumericFragments(spans, normalized.Text);

        var builder = new StringBuilder(text.Length);
        var position = 0;

        foreach (var span in spans)
        {
            // Partial Redaction Guard: checked once, on the merged span, on the normalized text.
            if (span.GuardId is not null && span.End < normalized.Text.Length && !Delimiters.Contains(normalized.Text[span.End]))
            {
                throw ScrubFailedException.ForPattern(span.GuardId);
            }

            var (originalStart, originalEnd) = normalized.ToOriginalRange(span.Start, span.End);

            builder.Append(text, position, originalStart - position);
            builder.Append(span.Replacement);
            position = originalEnd;
        }

        builder.Append(text, position, text.Length - position);

        return new ScrubResult(builder.ToString(), version);
    }

    /// <summary>
    /// Merges anything sharing at least one char (transitive); adjacent spans stay separate. Guarded and phone
    /// contributors are never dropped, whether they extend the span or sit inside it.
    /// </summary>
    private static List<Span> Merge(List<Hit> hits)
    {
        var spans = new List<Span>();

        foreach (var hit in hits)
        {
            if (spans.Count > 0 && hit.Start < spans[^1].End)
            {
                var previous = spans[^1];
                spans[^1] = previous with
                {
                    End = Math.Max(previous.End, hit.End),
                    GuardId = FirstOrdinal(previous.GuardId, hit.GuardId),
                    PhoneId = FirstOrdinal(previous.PhoneId, hit.PhoneId),
                };
            }
            else
            {
                spans.Add(new Span(hit.Start, hit.End, hit.Replacement, hit.GuardId, hit.PhoneId));
            }
        }

        return spans;
    }

    /// <summary>
    /// BD-96 (DS-15): an ASCII digit touching a span that a phone pattern contributed to means the match is only a
    /// fragment of a longer number, unless that digit belongs to another phone span (two complete adjacent numbers).
    /// </summary>
    private static void CheckPhoneNumericFragments(List<Span> spans, string normalized)
    {
        for (var i = 0; i < spans.Count; i++)
        {
            var span = spans[i];
            if (span.PhoneId is null)
            {
                continue;
            }

            // Spans are ordered and disjoint, so only the direct neighbor can cover the adjacent char.
            var coveredBefore = i > 0 && spans[i - 1].PhoneId is not null && spans[i - 1].End == span.Start;
            var coveredAfter = i + 1 < spans.Count && spans[i + 1].PhoneId is not null && spans[i + 1].Start == span.End;

            var fragmentBefore = !coveredBefore && span.Start > 0 && char.IsAsciiDigit(normalized[span.Start - 1]);
            var fragmentAfter = !coveredAfter && span.End < normalized.Length && char.IsAsciiDigit(normalized[span.End]);

            if (fragmentBefore || fragmentAfter)
            {
                throw ScrubFailedException.ForPattern(span.PhoneId);
            }
        }
    }

    /// <summary>The reported pattern id is the alphabetically first contributor (same as the Python reference).</summary>
    private static string? FirstOrdinal(string? current, string? candidate) =>
        current is null || (candidate is not null && string.CompareOrdinal(candidate, current) < 0) ? candidate : current;

    private readonly record struct Hit(int Start, int End, int Order, string Replacement, string? GuardId, string? PhoneId);

    private sealed record Span(int Start, int End, string Replacement, string? GuardId, string? PhoneId);
}
