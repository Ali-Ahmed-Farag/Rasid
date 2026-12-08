using Rasid.Application.Localization;

namespace Rasid.Application.Common.Exceptions;

public sealed class NotFoundException : AppException
{
    public NotFoundException(string? message = null, string code = ErrorCodes.NotFound)
        : base(code, message ?? Messages.Get(MessageKeys.ForCode(code)))
    {
    }
}