using Rasid.Application.Common;

namespace Rasid.Application.Localization;

/// <summary>
/// مفاتيح النصوص. رسائل أكواد الأخطاء مفتاحها = الـ code نفسه (ErrorCodes.*)، وباقي النصوص هنا.
/// </summary>
public static class MessageKeys
{
    public static class Auth
    {
        public const string InvalidCredentials = "auth.invalid_credentials";
        public const string SessionExpired = "auth.session_expired";
        public const string EmailTaken = "auth.email_taken";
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
    }

    /// <summary>مفتاح رسالة كود الخطأ = الكود نفسه.</summary>
    public static string ForCode(string errorCode) => errorCode;

    // بيربط الملف بـ ErrorCodes عشان الاختبار يتأكد إن كل كود له رسالة.
    internal static IReadOnlyList<string> ErrorCodeKeys => ErrorCodes.All;
}