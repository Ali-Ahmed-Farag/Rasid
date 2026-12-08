using Rasid.Application.Localization;

namespace Rasid.Application.Common.Exceptions;

public sealed class UnauthorizedException : AppException
{
    public UnauthorizedException(string? message = null)
        : base(ErrorCodes.Unauthorized, message ?? Messages.Get(ErrorCodes.Unauthorized))
    {
    }
}