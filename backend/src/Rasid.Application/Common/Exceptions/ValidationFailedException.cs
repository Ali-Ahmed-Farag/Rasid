namespace Rasid.Application.Common.Exceptions;

public sealed class ValidationFailedException : AppException
{
    public ValidationFailedException(
        IReadOnlyList<ApiErrorDetail> details,
        string message = "المدخلات غير صالحة.")
        : base(ErrorCodes.ValidationError, message)
    {
        Details = details;
    }

    public ValidationFailedException(string field, string message)
        : this([new ApiErrorDetail(field, message)])
    {
    }

    public IReadOnlyList<ApiErrorDetail> Details { get; }
}