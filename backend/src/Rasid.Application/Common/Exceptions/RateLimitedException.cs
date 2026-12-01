namespace Rasid.Application.Common.Exceptions;

public sealed class RateLimitedException : AppException
{
    public RateLimitedException(
        int? retryAfterSeconds = null,
        string message = "كتر عليك الطلبات، جرّب بعد شوية.")
        : base(ErrorCodes.RateLimited, message)
    {
        RetryAfterSeconds = retryAfterSeconds;
    }

    public int? RetryAfterSeconds { get; }
}