using Rasid.Application.Localization;

namespace Rasid.Application.Common.Exceptions;

public sealed class ConflictException : AppException
{
    public ConflictException(string? message = null)
        : base(ErrorCodes.Conflict, message ?? Messages.Get(ErrorCodes.Conflict))
    {
    }
}