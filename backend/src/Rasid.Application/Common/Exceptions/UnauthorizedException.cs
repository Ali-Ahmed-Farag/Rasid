namespace Rasid.Application.Common.Exceptions;

public sealed class UnauthorizedException : AppException
{
    public UnauthorizedException(string message = "لازم تسجل دخول الأول.")
        : base(ErrorCodes.Unauthorized, message)
    {
    }
}