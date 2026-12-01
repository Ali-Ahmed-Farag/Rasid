namespace Rasid.Application.Common.Exceptions;

/// <summary>أساس كل الأخطاء المتوقعة. الـ Code من ErrorCodes، والـ HTTP status يتحدد في الـ Api.</summary>
public class AppException : Exception
{
    public AppException(string code, string message, Exception? innerException = null)
        : base(message, innerException)
    {
        Code = code;
    }

    public string Code { get; }
}