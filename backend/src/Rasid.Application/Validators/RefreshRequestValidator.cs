using FluentValidation;
using Rasid.Application.DTOs.Auth;

namespace Rasid.Application.Validators;

public sealed class RefreshRequestValidator : AbstractValidator<RefreshRequest>
{
    /// <summary>الرمز 256 bit (حوالي 43 حرف base64url). السقف حماية بس.</summary>
    public const int MaxTokenLength = 512;

    public RefreshRequestValidator()
    {
        RuleFor(x => x.RefreshToken)
            .Cascade(CascadeMode.Stop)
            .NotEmpty().WithMessage("الرمز مطلوب.")
            .MaximumLength(MaxTokenLength).WithMessage("الرمز طويل أوي.");
    }
}
