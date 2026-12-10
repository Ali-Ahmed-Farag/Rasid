using Rasid.Application.Common;

namespace Rasid.Application.Localization;

/// <summary>
/// Message keys. Error code messages use the code itself (ErrorCodes.*); other texts live here.
/// </summary>
public static class MessageKeys
{
    public static class Auth
    {
        public const string InvalidCredentials = "auth.invalid_credentials";
        public const string SessionExpired = "auth.session_expired";
        public const string EmailTaken = "auth.email_taken";
    }

    public static class Scans
    {
        public const string AlreadyFinished = "scan.already_finished";
        public const string SourceModelAnalysis = "sources.model_analysis";
        public const string SourceUserReports = "sources.user_reports";
    }

    public static class Validation
    {
        public const string InvalidValue = "validation.invalid_value";
        public const string EmailRequired = "validation.email.required";
        public const string EmailTooLong = "validation.email.too_long";
        public const string EmailInvalid = "validation.email.invalid";
        public const string PasswordRequired = "validation.password.required";
        public const string PasswordMinLength = "validation.password.min_length";
        public const string PasswordMaxLength = "validation.password.max_length";
        public const string PasswordNeedsLetter = "validation.password.needs_letter";
        public const string PasswordNeedsDigit = "validation.password.needs_digit";
        public const string DisplayNameRequired = "validation.display_name.required";
        public const string DisplayNameLength = "validation.display_name.length";
        public const string TokenRequired = "validation.token.required";
        public const string TokenTooLong = "validation.token.too_long";
        public const string DeviceIdInvalid = "validation.device_id.invalid";
        public const string ScanInputTypeInvalid = "validation.scan.input_type_invalid";
        public const string ScanContentRequired = "validation.scan.content_required";
        public const string ScanTextTooLong = "validation.scan.text_too_long";
        public const string ScanLinkTooLong = "validation.scan.link_too_long";
        public const string ScanLinkInvalid = "validation.scan.link_invalid";
        public const string PageMin = "validation.page.min";
        public const string PageSizeRange = "validation.page_size.range";
    }

    /// <summary>Error code message key equals the code itself.</summary>
    public static string ForCode(string errorCode) => errorCode;

    internal static IReadOnlyList<string> ErrorCodeKeys => ErrorCodes.All;
}