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

    public static class Reports
    {
        public const string ScanNotCompleted = "report.scan_not_completed";
        public const string Duplicate = "report.duplicate";
        public const string NoText = "report.no_text";
        public const string AlreadyReviewed = "report.already_reviewed";
        public const string OutcomeConflict = "report.outcome_conflict";
    }

    public static class ModelQuality
    {
        public const string Duplicate = "model_quality.duplicate";
    }

    public static class Users
    {
        public const string LastAdmin = "user.last_admin";
        public const string LastAdminDemotion = "user.last_admin_demotion";
        public const string OwnRole = "user.own_role";
    }

    public static class Validation
    {
        public const string InvalidValue = "validation.invalid_value";
        public const string RoleInvalid = "validation.role.invalid";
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
        public const string LimitRange = "validation.limit.range";
        public const string ReportSourceExactlyOne = "validation.report.source_exactly_one";
        public const string ReportScanIdInvalid = "validation.report.scan_id_invalid";
        public const string ReportConsentRequired = "validation.report.consent_required";
        public const string ReportTextLength = "validation.report.text_length";
        public const string ReviewDecisionInvalid = "validation.review.decision_invalid";
        public const string ReviewCategoryInvalid = "validation.review.category_invalid";
        public const string ReviewCategoryRequired = "validation.review.category_required";
        public const string ReviewNoteTooLong = "validation.review.note_too_long";
        public const string OutcomeInvalid = "validation.outcome.invalid";
        public const string DatasetVersionRequired = "validation.dataset_version.required";
        public const string DatasetVersionInvalid = "validation.dataset_version.invalid";
        public const string DeleteConfirmationRequired = "validation.delete.confirmation_required";
        public const string TrendsRangeOrder = "validation.trends.range_order";
        public const string TrendsRangeTooLong = "validation.trends.range_too_long";
        public const string AuditActionInvalid = "validation.audit.action_invalid";
        public const string AuditRangeOrder = "validation.audit.range_order";
        public const string ModelQualitySchema = "validation.model_quality.schema";
        public const string TestSetInvalid = "validation.model_quality.test_set";
        public const string AlertTitleLength = "validation.alert.title_length";
        public const string AlertDescriptionLength = "validation.alert.description_length";
        public const string AlertEndsInPast = "validation.alert.ends_in_past";
        public const string AlertEndsBeforeStart = "validation.alert.ends_before_start";
        public const string DateTimeZone = "validation.date.time_zone_required";
        public const string DevicePlatformInvalid = "validation.device.platform";
        public const string DeviceTokenInvalid = "validation.device.token";
    }

    /// <summary>Error code message key equals the code itself.</summary>
    public static string ForCode(string errorCode) => errorCode;

    internal static IReadOnlyList<string> ErrorCodeKeys => ErrorCodes.All;
}
