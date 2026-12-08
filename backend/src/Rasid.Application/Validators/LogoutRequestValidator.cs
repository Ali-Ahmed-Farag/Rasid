using FluentValidation;
using Rasid.Application.DTOs.Auth;
using Rasid.Application.Localization;

namespace Rasid.Application.Validators;

public sealed class LogoutRequestValidator : AbstractValidator<LogoutRequest>
{
    public LogoutRequestValidator()
    {
        RuleFor(x => x.RefreshToken)
            .Cascade(CascadeMode.Stop)
            .NotEmpty().WithMessage(_ => Messages.Get(MessageKeys.Validation.TokenRequired))
            .MaximumLength(RefreshRequestValidator.MaxTokenLength)
            .WithMessage(_ => Messages.Get(MessageKeys.Validation.TokenTooLong));

        RuleFor(x => x.DeviceId)
            .NotEqual(Guid.Empty).WithMessage(_ => Messages.Get(MessageKeys.Validation.DeviceIdInvalid))
            .When(x => x.DeviceId.HasValue);
    }
}