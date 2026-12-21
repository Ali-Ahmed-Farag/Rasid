using System.Text;
using Rasid.Application.Common.Exceptions;
using Rasid.Application.Interfaces;

namespace Rasid.Infrastructure.Pii;

/// <summary>
/// Mandatory PII scrub (BD-90, BD-93, Partial Redaction Guard). Detection runs on the normalized text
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
            var guarded = GuardedPatternIds.Contains(patterns[order].Id);

            foreach (System.Text.RegularExpressions.Match match in patterns[order].Regex.Matches(normalized.Text))
            {
                if (match.Length == 0)
                {
                    throw new ScrubFailedException();
                }

                hits.Add(new Hit(match.Index, match.Index + match.Length, order, patterns[order].Replacement, guarded));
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

        var builder = new StringBuilder(text.Length);
        var position = 0;
        var i = 0;

        while (i < hits.Count)
        {
            var first = hits[i];
            var end = first.End;
            var guarded = first.Guarded;
            i++;

            // Merge anything sharing at least one char (transitive). Adjacent spans stay separate.
            // A guarded contributor is never dropped, whether it extends the span or sits inside it.
            while (i < hits.Count && hits[i].Start < end)
            {
                end = Math.Max(end, hits[i].End);
                guarded |= hits[i].Guarded;
                i++;
            }

            // Partial Redaction Guard: checked once, on the merged span, on the normalized text.
            if (guarded && end < normalized.Text.Length && !Delimiters.Contains(normalized.Text[end]))
            {
                throw new ScrubFailedException();
            }

            var (originalStart, originalEnd) = normalized.ToOriginalRange(first.Start, end);

            builder.Append(text, position, originalStart - position);
            builder.Append(first.Replacement);
            position = originalEnd;
        }

        builder.Append(text, position, text.Length - position);

        return new ScrubResult(builder.ToString(), version);
    }

    private readonly record struct Hit(int Start, int End, int Order, string Replacement, bool Guarded);
}