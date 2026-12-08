using FluentValidation;
using Rasid.Application.DTOs.Auth;
using Rasid.Application.Localization;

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
            .NotEmpty().WithMessage(_ => Messages.Get(MessageKeys.Validation.DisplayNameRequired))
            .Must(name => name.Trim().Length is >= 2 and <= 60)
            .WithMessage(_ => Messages.Get(MessageKeys.Validation.DisplayNameLength));
    }
}