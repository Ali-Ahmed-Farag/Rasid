namespace Rasid.Application.Common.Exceptions;

/// <summary>فشل في نداء rasid-ai. Retryable بيحدد لو الـ ScanProcessor يقدر يعيد المحاولة.</summary>
public sealed class AiCallException : AppException
{
    public AiCallException(
        string code,
        bool retryable,
        string message,
        Exception? innerException = null)
        : base(code, message, innerException)
    {
        Retryable = retryable;
    }

    public bool Retryable { get; }
}