using FluentValidation;
using Rasid.Application.DTOs.Trends;
using Rasid.Application.Localization;

namespace Rasid.Application.Validators;

public sealed class TrendRangeValidator : AbstractValidator<TrendRange>
{
    public TrendRangeValidator()
    {
        RuleFor(x => x.From)
            .Must((range, from) => from <= range.To)
            .WithMessage(_ => Messages.Get(MessageKeys.Validation.TrendsRangeOrder));

        RuleFor(x => x.To)
            .Must((range, _) => range.Days <= TrendRange.MaxDays)
            .WithMessage(_ => Messages.Format(MessageKeys.Validation.TrendsRangeTooLong, TrendRange.MaxDays));
    }
}
