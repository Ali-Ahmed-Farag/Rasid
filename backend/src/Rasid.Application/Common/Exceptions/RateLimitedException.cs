using Rasid.Application.Localization;

namespace Rasid.Application.Common.Exceptions;

public sealed class RateLimitedException : AppException
{
    public RateLimitedException(int? retryAfterSeconds = null, string? message = null)
        : base(ErrorCodes.RateLimited, message ?? Messages.Get(ErrorCodes.RateLimited))
    {
        RetryAfterSeconds = retryAfterSeconds;
    }

    public int? RetryAfterSeconds { get; }
}