using FluentValidation;
using Rasid.Application.Common;
using Rasid.Application.Localization;

namespace Rasid.Application.Validators;

public sealed class PageQueryValidator : AbstractValidator<PageQuery>
{
    public PageQueryValidator()
    {
        RuleFor(x => x.Page)
            .GreaterThanOrEqualTo(1)
            .WithMessage(_ => Messages.Get(MessageKeys.Validation.PageMin));

        RuleFor(x => x.PageSize)
            .InclusiveBetween(1, PageQuery.MaxPageSize)
            .WithMessage(_ => Messages.Format(MessageKeys.Validation.PageSizeRange, PageQuery.MaxPageSize));
    }
}