using System.Text.RegularExpressions;
using FluentValidation;
using Rasid.Application.DTOs.Internal;
using Rasid.Application.Localization;
using Rasid.Domain.Entities;

namespace Rasid.Application.Validators;

public sealed class ReportOutcomeRequestValidator : AbstractValidator<ReportOutcomeRequest>
{
    // \z and not $: $ also matches before a trailing newline.
    private static readonly Regex DatasetVersionFormat = new(
        $@"\A[A-Za-z0-9._-]{{1,{Report.MaxDatasetVersionLength}}}\z",
        RegexOptions.CultureInvariant);

    public ReportOutcomeRequestValidator()
    {
        RuleFor(x => x.Outcome)
            .Cascade(CascadeMode.Stop)
            .NotNull().WithMessage(_ => Messages.Get(MessageKeys.Validation.OutcomeInvalid))
            .IsInEnum().WithMessage(_ => Messages.Get(MessageKeys.Validation.OutcomeInvalid));

        RuleFor(x => x.DatasetVersion)
            .NotNull()
            .WithMessage(_ => Messages.Get(MessageKeys.Validation.DatasetVersionRequired))
            .When(x => x.Outcome == ReportOutcome.Ingested);

        RuleFor(x => x.DatasetVersion)
            .Must(version => DatasetVersionFormat.IsMatch(version!))
            .WithMessage(_ => Messages.Get(MessageKeys.Validation.DatasetVersionInvalid))
            .When(x => x.DatasetVersion is not null);
    }
}
