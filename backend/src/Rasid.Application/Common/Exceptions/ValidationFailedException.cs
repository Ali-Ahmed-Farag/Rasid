using Rasid.Application.Localization;

namespace Rasid.Application.Common.Exceptions;

public sealed class ValidationFailedException : AppException
{
    public ValidationFailedException(IReadOnlyList<ApiErrorDetail> details, string? message = null)
        : base(ErrorCodes.ValidationError, message ?? Messages.Get(ErrorCodes.ValidationError))
    {
        Details = details;
    }

    public ValidationFailedException(string field, string message)
        : this([new ApiErrorDetail(field, message)])
    {
    }

    public IReadOnlyList<ApiErrorDetail> Details { get; }
}