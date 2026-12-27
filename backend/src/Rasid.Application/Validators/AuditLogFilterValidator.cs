using FluentValidation;
using Rasid.Application.Common;
using Rasid.Application.DTOs.Admin;
using Rasid.Application.Localization;

namespace Rasid.Application.Validators;

public sealed class AuditLogFilterValidator : AbstractValidator<AuditLogFilter>
{
    public AuditLogFilterValidator()
    {
        RuleFor(x => x.Action)
            .Must(action => action is null || AuditActions.All.Contains(action))
            .WithMessage(_ => Messages.Get(MessageKeys.Validation.AuditActionInvalid));

        RuleFor(x => x.From)
            .Must((filter, from) => from is null || filter.To is null || from <= filter.To)
            .WithMessage(_ => Messages.Get(MessageKeys.Validation.AuditRangeOrder));
    }
}
