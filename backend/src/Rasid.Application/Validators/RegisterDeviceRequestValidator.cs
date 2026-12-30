using FluentValidation;
using Rasid.Application.DTOs.Devices;
using Rasid.Application.Localization;
using Rasid.Domain.Entities;
using Rasid.Domain.Enums;

namespace Rasid.Application.Validators;

public sealed class RegisterDeviceRequestValidator : AbstractValidator<RegisterDeviceRequest>
{
    public RegisterDeviceRequestValidator()
    {
        RuleFor(x => x.Platform)
            .Equal(nameof(DevicePlatform.Android))
            .WithMessage(_ => Messages.Get(MessageKeys.Validation.DevicePlatformInvalid));

        RuleFor(x => x.Token)
            .Must(token => token is { Length: >= 1 and <= Device.MaxTokenLength }
                && !token.Any(char.IsWhiteSpace))
            .WithMessage(_ => Messages.Format(MessageKeys.Validation.DeviceTokenInvalid, Device.MaxTokenLength));
    }
}
