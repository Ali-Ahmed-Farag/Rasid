using FluentValidation;
using Rasid.Application.DTOs.Users;
using Rasid.Application.Localization;

namespace Rasid.Application.Validators;

public sealed class DeleteMyDataRequestValidator : AbstractValidator<DeleteMyDataRequest>
{
    public DeleteMyDataRequestValidator()
    {
        RuleFor(x => x.Confirmation)
            .Equal(true)
            .WithMessage(_ => Messages.Get(MessageKeys.Validation.DeleteConfirmationRequired));
    }
}
