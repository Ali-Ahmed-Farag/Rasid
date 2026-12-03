using FluentValidation;
using Rasid.Application.DTOs.Auth;

namespace Rasid.Application.Validators;

public sealed class LogoutRequestValidator : AbstractValidator<LogoutRequest>
{
    public LogoutRequestValidator()
    {
        RuleFor(x => x.RefreshToken)
            .Cascade(CascadeMode.Stop)
            .NotEmpty().WithMessage("الرمز مطلوب.")
            .MaximumLength(RefreshRequestValidator.MaxTokenLength).WithMessage("الرمز طويل أوي.");

        RuleFor(x => x.DeviceId)
            .NotEqual(Guid.Empty).WithMessage("معرّف الجهاز غير صالح.")
            .When(x => x.DeviceId.HasValue);
    }
}
