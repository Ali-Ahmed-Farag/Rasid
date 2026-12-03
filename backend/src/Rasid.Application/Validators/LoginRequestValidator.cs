using FluentValidation;
using Rasid.Application.DTOs.Auth;
using Rasid.Application.Services;

namespace Rasid.Application.Validators;

public sealed class LoginRequestValidator : AbstractValidator<LoginRequest>
{
    public LoginRequestValidator()
    {
        RuleFor(x => x.Email).MustBeValidEmail();

        // مش بنطبّق سياسة كلمة السر هنا (مش بنكشف قواعدها لمين بيجرّب)، بس سقف الطول
        // عشان ما نعملش hash لنص ضخم.
        RuleFor(x => x.Password)
            .Cascade(CascadeMode.Stop)
            .NotEmpty().WithMessage("كلمة السر مطلوبة.")
            .MaximumLength(PasswordPolicy.MaxLength)
            .WithMessage($"كلمة السر طويلة أوي (الحد {PasswordPolicy.MaxLength} حرف).");
    }
}
