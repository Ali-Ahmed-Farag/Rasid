using Rasid.Application.Localization;

namespace Rasid.Application.Common.Exceptions;

public sealed class ForbiddenException : AppException
{
    public ForbiddenException(string? message = null)
        : base(ErrorCodes.Forbidden, message ?? Messages.Get(ErrorCodes.Forbidden))
    {
    }
}