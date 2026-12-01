namespace Rasid.Application.Common.Exceptions;

public sealed class ConflictException : AppException
{
    public ConflictException(string message = "الطلب بيتعارض مع الحالة الحالية.")
        : base(ErrorCodes.Conflict, message)
    {
    }
}