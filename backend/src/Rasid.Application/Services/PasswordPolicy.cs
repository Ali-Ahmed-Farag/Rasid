namespace Rasid.Application.Services;

/// <summary>سياسة كلمة السر (BD-74): من 8 إلى 64، فيها حرف ورقم.</summary>
public static class PasswordPolicy
{
    public const int MinLength = 8;

    public const int MaxLength = 64;

    public static bool HasLetter(string? password) => password?.Any(char.IsLetter) ?? false;

    public static bool HasDigit(string? password) => password?.Any(char.IsDigit) ?? false;

    public static bool IsValid(string? password) =>
        password is not null
        && password.Length is >= MinLength and <= MaxLength
        && HasLetter(password)
        && HasDigit(password);
}
