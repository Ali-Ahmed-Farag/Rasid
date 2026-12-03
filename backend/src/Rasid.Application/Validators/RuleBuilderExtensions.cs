using FluentValidation;
using Rasid.Application.Services;

namespace Rasid.Application.Validators;

public static class RuleBuilderExtensions
{
    /// <summary>الإيميل: مطلوب، حتى 256، صيغة صحيحة (قسم 12 في الـ Reference).</summary>
    public static IRuleBuilderOptions<T, string> MustBeValidEmail<T>(this IRuleBuilderInitial<T, string> ruleBuilder) =>
        ruleBuilder
            .Cascade(CascadeMode.Stop)
            .NotEmpty().WithMessage("الإيميل مطلوب.")
            .MaximumLength(256).WithMessage("الإيميل طويل أوي (الحد 256 حرف).")
            .EmailAddress().WithMessage("صيغة الإيميل مش صحيحة.");

    /// <summary>كلمة السر: من 8 إلى 64، فيها حرف ورقم (BD-74).</summary>
    public static IRuleBuilderOptions<T, string> MustMeetPasswordPolicy<T>(this IRuleBuilderInitial<T, string> ruleBuilder) =>
        ruleBuilder
            .Cascade(CascadeMode.Stop)
            .NotEmpty().WithMessage("كلمة السر مطلوبة.")
            .MinimumLength(PasswordPolicy.MinLength)
            .WithMessage($"كلمة السر لازم تكون {PasswordPolicy.MinLength} حروف على الأقل.")
            .MaximumLength(PasswordPolicy.MaxLength)
            .WithMessage($"كلمة السر طويلة أوي (الحد {PasswordPolicy.MaxLength} حرف).")
            .Must(PasswordPolicy.HasLetter).WithMessage("كلمة السر لازم فيها حرف.")
            .Must(PasswordPolicy.HasDigit).WithMessage("كلمة السر لازم فيها رقم.");
}
