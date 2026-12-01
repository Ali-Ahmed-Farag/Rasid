namespace Rasid.Application.Common.Exceptions;

public sealed class ScrubFailedException : AppException
{
    public ScrubFailedException(
        string message = "مقدرناش نحمي البيانات الحساسة في النص، فما اتحفظش.",
        Exception? innerException = null)
        : base(ErrorCodes.PiiScrubFailed, message, innerException)
    {
    }
}