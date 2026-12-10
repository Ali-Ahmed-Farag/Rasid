using FluentValidation;
using Rasid.Application.DTOs.Scans;
using Rasid.Application.Localization;
using Rasid.Application.Options;
using Rasid.Domain.Enums;
using Rasid.Domain.ValueObjects;

namespace Rasid.Application.Validators;

public sealed class CreateScanRequestValidator : AbstractValidator<CreateScanRequest>
{
    public CreateScanRequestValidator()
    {
        RuleFor(x => x.InputType)
            .Must(type => type is InputType.Text or InputType.Link)
            .WithMessage(_ => Messages.Get(MessageKeys.Validation.ScanInputTypeInvalid));

        RuleFor(x => x.Content)
            .Cascade(CascadeMode.Stop)
            .NotEmpty()
            .WithMessage(_ => Messages.Get(MessageKeys.Validation.ScanContentRequired))
            .Must(content => !string.IsNullOrWhiteSpace(content))
            .WithMessage(_ => Messages.Get(MessageKeys.Validation.ScanContentRequired));

        When(x => x.InputType == InputType.Text && !string.IsNullOrWhiteSpace(x.Content), () =>
        {
            RuleFor(x => x.Content)
                .Must(content => LocalizedText.CountCodePoints(content) <= ScanOptions.DefaultTextMaxChars)
                .WithMessage(_ => Messages.Format(MessageKeys.Validation.ScanTextTooLong, ScanOptions.DefaultTextMaxChars));
        });

        When(x => x.InputType == InputType.Link && !string.IsNullOrWhiteSpace(x.Content), () =>
        {
            RuleFor(x => x.Content)
                .Cascade(CascadeMode.Stop)
                .Must(content => content.Trim().Length <= ScanOptions.DefaultLinkMaxChars)
                .WithMessage(_ => Messages.Format(MessageKeys.Validation.ScanLinkTooLong, ScanOptions.DefaultLinkMaxChars))
                .Must(IsValidLink)
                .WithMessage(_ => Messages.Get(MessageKeys.Validation.ScanLinkInvalid));
        });
    }

    private static bool IsValidLink(string content)
    {
        var trimmed = content.Trim();

        if (trimmed.Any(char.IsWhiteSpace))
        {
            return false;
        }

        if (!Uri.TryCreate(trimmed, UriKind.Absolute, out var uri))
        {
            return false;
        }

        if (uri.Scheme != Uri.UriSchemeHttp && uri.Scheme != Uri.UriSchemeHttps)
        {
            return false;
        }

        if (!string.IsNullOrEmpty(uri.UserInfo) || string.IsNullOrWhiteSpace(uri.Host))
        {
            return false;
        }

        return true;
    }
}