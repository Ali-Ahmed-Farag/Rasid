using Rasid.Application.Localization;

namespace Rasid.Application.Common.Exceptions;

public sealed class ScrubFailedException : AppException
{
    public ScrubFailedException(string? message = null, Exception? innerException = null)
        : base(ErrorCodes.PiiScrubFailed, message ?? Messages.Get(ErrorCodes.PiiScrubFailed), innerException)
    {
    }

    /// <summary>
    /// Set only when a detection rule or guard rejected the text (canonical scrub failure). It is a pattern id from
    /// patterns.json, never content. Null for every other failure (patterns not loaded, unexpected error).
    /// </summary>
    public string? PatternId { get; private init; }

    public static ScrubFailedException ForPattern(string patternId) => new() { PatternId = patternId };
}
