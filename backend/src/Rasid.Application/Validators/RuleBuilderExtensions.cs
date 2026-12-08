using FluentValidation;
using Rasid.Application.Localization;
using Rasid.Application.Services;

namespace Rasid.Application.Validators;

public static class RuleBuilderExtensions
{
    /// <summary>الإيميل: مطلوب، حتى 256، صيغة صحيحة (قسم 12 في الـ Reference).</summary>
    public static IRuleBuilderOptions<T, string> MustBeValidEmail<T>(this IRuleBuilderInitial<T, string> ruleBuilder) =>
        ruleBuilder
            .Cascade(CascadeMode.Stop)
            .NotEmpty().WithMessage(_ => Messages.Get(MessageKeys.Validation.EmailRequired))
            .MaximumLength(256).WithMessage(_ => Messages.Get(MessageKeys.Validation.EmailTooLong))
            .EmailAddress().WithMessage(_ => Messages.Get(MessageKeys.Validation.EmailInvalid));

    /// <summary>كلمة السر: من 8 إلى 64، فيها حرف ورقم (BD-74).</summary>
    public static IRuleBuilderOptions<T, string> MustMeetPasswordPolicy<T>(this IRuleBuilderInitial<T, string> ruleBuilder) =>
        ruleBuilder
            .Cascade(CascadeMode.Stop)
            .NotEmpty().WithMessage(_ => Messages.Get(MessageKeys.Validation.PasswordRequired))
            .MinimumLength(PasswordPolicy.MinLength)
            .WithMessage(_ => Messages.Format(MessageKeys.Validation.PasswordMinLength, PasswordPolicy.MinLength))
            .MaximumLength(PasswordPolicy.MaxLength)
            .WithMessage(_ => Messages.Format(MessageKeys.Validation.PasswordMaxLength, PasswordPolicy.MaxLength))
            .Must(PasswordPolicy.HasLetter).WithMessage(_ => Messages.Get(MessageKeys.Validation.PasswordNeedsLetter))
            .Must(PasswordPolicy.HasDigit).WithMessage(_ => Messages.Get(MessageKeys.Validation.PasswordNeedsDigit));
}