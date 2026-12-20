using System.Text;
using Rasid.Application.Common.Exceptions;
using Rasid.Application.Interfaces;

namespace Rasid.Infrastructure.Pii;

/// <summary>
/// Mandatory PII scrub (BD-90, BD-93). Detection runs on the normalized text; replacement runs on the
/// ORIGINAL text through the offset map. Fail-closed: any failure throws ScrubFailedException and a
/// partial result is never returned. Nothing here logs, and no exception carries text or matches.
/// </summary>
public sealed class Scrubber : IScrubber
{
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
            foreach (System.Text.RegularExpressions.Match match in patterns[order].Regex.Matches(normalized.Text))
            {
                if (match.Length == 0)
                {
                    throw new ScrubFailedException();
                }

                hits.Add(new Hit(match.Index, match.Index + match.Length, order, patterns[order].Replacement));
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
            i++;

            // Merge anything sharing at least one char (transitive). Adjacent spans stay separate.
            while (i < hits.Count && hits[i].Start < end)
            {
                if (hits[i].End > end)
                {
                    end = hits[i].End;
                }

                i++;
            }

            var (originalStart, originalEnd) = normalized.ToOriginalRange(first.Start, end);

            builder.Append(text, position, originalStart - position);
            builder.Append(first.Replacement);
            position = originalEnd;
        }

        builder.Append(text, position, text.Length - position);

        return new ScrubResult(builder.ToString(), version);
    }

    private readonly record struct Hit(int Start, int End, int Order, string Replacement);
}