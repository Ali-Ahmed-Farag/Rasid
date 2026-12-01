namespace Rasid.Application.Common.Exceptions;

public sealed class ForbiddenException : AppException
{
    public ForbiddenException(string message = "ماعندكش صلاحية للعملية دي.")
        : base(ErrorCodes.Forbidden, message)
    {
    }
}