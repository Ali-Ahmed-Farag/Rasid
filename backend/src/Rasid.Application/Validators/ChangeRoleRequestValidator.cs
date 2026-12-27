using FluentValidation;
using Rasid.Application.DTOs.Admin;
using Rasid.Application.Localization;

namespace Rasid.Application.Validators;

public sealed class ChangeRoleRequestValidator : AbstractValidator<ChangeRoleRequest>
{
    public ChangeRoleRequestValidator()
    {
        RuleFor(x => x.Role)
            .Cascade(CascadeMode.Stop)
            .NotNull().WithMessage(_ => Messages.Get(MessageKeys.Validation.RoleInvalid))
            .IsInEnum().WithMessage(_ => Messages.Get(MessageKeys.Validation.RoleInvalid));
    }
}
