using FluentValidation;
using Rasid.Application.DTOs.Reports;
using Rasid.Application.Localization;
using Rasid.Domain.Entities;
using Rasid.Domain.Enums;

namespace Rasid.Application.Validators;

public sealed class ReviewReportRequestValidator : AbstractValidator<ReviewReportRequest>
{
    public ReviewReportRequestValidator()
    {
        RuleFor(x => x.Decision)
            .Cascade(CascadeMode.Stop)
            .NotNull().WithMessage(_ => Messages.Get(MessageKeys.Validation.ReviewDecisionInvalid))
            .IsInEnum().WithMessage(_ => Messages.Get(MessageKeys.Validation.ReviewDecisionInvalid));

        // Reject drops the category and the note, so they are only checked on Accept.
        When(x => x.Decision == ReviewAction.Accept, () =>
        {
            RuleFor(x => x.Category)
                .IsInEnum()
                .WithMessage(_ => Messages.Get(MessageKeys.Validation.ReviewCategoryInvalid));

            // UTF-16 length, same as the column. Growth caused by scrubbing is cut by the service.
            RuleFor(x => x.Note)
                .Must(note => note is null || note.Trim().Length <= Report.MaxReviewNoteLength)
                .WithMessage(_ => Messages.Format(MessageKeys.Validation.ReviewNoteTooLong, Report.MaxReviewNoteLength));
        });
    }
}
