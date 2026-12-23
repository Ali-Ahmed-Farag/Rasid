using FluentValidation;
using Rasid.Application.DTOs.Reports;
using Rasid.Application.Localization;
using Rasid.Application.Options;
using Rasid.Domain.ValueObjects;

namespace Rasid.Application.Validators;

public sealed class CreateReportRequestValidator : AbstractValidator<CreateReportRequest>
{
    public const int TextMinChars = 10;

    public CreateReportRequestValidator()
    {
        RuleFor(x => x.ConsentGiven)
            .Equal(true)
            .WithMessage(_ => Messages.Get(MessageKeys.Validation.ReportConsentRequired));

        RuleFor(x => x.ScanId)
            .NotEqual(Guid.Empty)
            .WithMessage(_ => Messages.Get(MessageKeys.Validation.ReportScanIdInvalid))
            .When(x => x.ScanId.HasValue);

        RuleFor(x => x.Text)
            .Must((request, text) => request.ScanId.HasValue == string.IsNullOrWhiteSpace(text))
            .WithMessage(_ => Messages.Get(MessageKeys.Validation.ReportSourceExactlyOne));

        // Measured on the input before scrubbing, in code points.
        RuleFor(x => x.Text)
            .Must(text => LocalizedText.CountCodePoints(text!.Trim()) is >= TextMinChars and <= ScanOptions.DefaultTextMaxChars)
            .WithMessage(_ => Messages.Format(
                MessageKeys.Validation.ReportTextLength,
                TextMinChars,
                ScanOptions.DefaultTextMaxChars))
            .When(x => !x.ScanId.HasValue && !string.IsNullOrWhiteSpace(x.Text));
    }
}
