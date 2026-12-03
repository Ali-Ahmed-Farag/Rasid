using FluentValidation;
using Rasid.Application.Common;
using Rasid.Application.Common.Exceptions;

namespace Rasid.Application.Validators;

public static class ValidationExtensions
{
    /// <summary>
    /// بيشغّل الـ validator ولو فيه أخطاء بيرمي ValidationFailedException
    /// (→ 400 validation_error بـ details: [{ field, message }] وأسماء الحقول camelCase).
    /// </summary>
    public static void EnsureValid<T>(this IValidator<T> validator, T instance)
    {
        var result = validator.Validate(instance);

        if (result.IsValid)
        {
            return;
        }

        var details = result.Errors
            .Select(e => new ApiErrorDetail(ToCamelCase(e.PropertyName), e.ErrorMessage))
            .ToArray();

        throw new ValidationFailedException(details);
    }

    private static string ToCamelCase(string name) =>
        string.IsNullOrEmpty(name) ? name : char.ToLowerInvariant(name[0]) + name[1..];
}
