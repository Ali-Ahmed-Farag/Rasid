using FluentValidation;
using Rasid.Application.DTOs.Alerts;
using Rasid.Application.Interfaces;
using Rasid.Application.Localization;
using Rasid.Domain.Entities;

namespace Rasid.Application.Validators;

public sealed class CreateAlertRequestValidator : AbstractValidator<CreateAlertRequest>
{
    public CreateAlertRequestValidator(IClock clock)
    {
        RuleFor(x => x.Title)
            .Must(title => title?.Trim().Length is >= Alert.MinTitleLength and <= Alert.MaxTitleLength)
            .WithMessage(_ => Messages.Format(
                MessageKeys.Validation.AlertTitleLength, Alert.MinTitleLength, Alert.MaxTitleLength));

        RuleFor(x => x.Description)
            .Must(text => text?.Trim().Length is >= 1 and <= Alert.MaxDescriptionLength)
            .WithMessage(_ => Messages.Format(
                MessageKeys.Validation.AlertDescriptionLength, Alert.MaxDescriptionLength));

        RuleFor(x => x.StartsAt)
            .Must(HasTimeZone)
            .WithMessage(_ => Messages.Get(MessageKeys.Validation.DateTimeZone));

        RuleFor(x => x.EndsAt)
            .Cascade(CascadeMode.Stop)
            .Must(HasTimeZone)
            .WithMessage(_ => Messages.Get(MessageKeys.Validation.DateTimeZone))
            .Must(end => end is null || end.Value.ToUniversalTime() > clock.UtcNow)
            .WithMessage(_ => Messages.Get(MessageKeys.Validation.AlertEndsInPast))
            .Must((request, end) => end is null
                || !HasTimeZone(request.StartsAt)
                || end.Value.ToUniversalTime() >= (request.StartsAt?.ToUniversalTime() ?? clock.UtcNow))
            .WithMessage(_ => Messages.Get(MessageKeys.Validation.AlertEndsBeforeStart));
    }

    // JSON without "Z" or an offset is read as Unspecified, and guessing it would shift the alert by hours.
    private static bool HasTimeZone(DateTime? value) => value is null || value.Value.Kind != DateTimeKind.Unspecified;
}
