namespace Rasid.Application.Common.Exceptions;

public sealed class NotFoundException : AppException
{
    public NotFoundException(string message = "المورد غير موجود.", string code = ErrorCodes.NotFound)
        : base(code, message)
    {
    }
}