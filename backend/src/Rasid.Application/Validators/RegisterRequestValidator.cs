using FluentValidation;
using Rasid.Application.DTOs.Auth;

namespace Rasid.Application.Validators;

public sealed class RegisterRequestValidator : AbstractValidator<RegisterRequest>
{
    public RegisterRequestValidator()
    {
        RuleFor(x => x.Email).MustBeValidEmail();

        RuleFor(x => x.Password).MustMeetPasswordPolicy();

        // الطول بعد التنظيف (User.Create بيعمل Trim).
        RuleFor(x => x.DisplayName)
            .Cascade(CascadeMode.Stop)
            .NotEmpty().WithMessage("الاسم مطلوب.")
            .Must(name => name.Trim().Length is >= 2 and <= 60)
            .WithMessage("الاسم لازم يكون من 2 إلى 60 حرف.");
    }
}
