using Rasid.Application.Localization;

namespace Rasid.Application.Common.Exceptions;

public sealed class ScrubFailedException : AppException
{
    public ScrubFailedException(string? message = null, Exception? innerException = null)
        : base(ErrorCodes.PiiScrubFailed, message ?? Messages.Get(ErrorCodes.PiiScrubFailed), innerException)
    {
    }
}