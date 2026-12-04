using Microsoft.AspNetCore.Identity;
using Rasid.Application.Interfaces;

namespace Rasid.Infrastructure.Services;

/// <summary>
/// PasswordHasher الافتراضي (PBKDF2 بـ salt عشوائي). عمدًا من غير logger (BD-84).
/// </summary>
public sealed class PasswordService : IPasswordService
{
    // الـ hasher مش بيستخدم الـ user فعليًا، بس الـ API بيطلبه.
    private static readonly object Subject = new();

    private readonly PasswordHasher<object> _hasher = new();

    public string Hash(string password) => _hasher.HashPassword(Subject, password);

    public bool Verify(string passwordHash, string password)
    {
        if (string.IsNullOrEmpty(passwordHash))
        {
            return false;
        }

        try
        {
            var result = _hasher.VerifyHashedPassword(Subject, passwordHash, password);

            return result is PasswordVerificationResult.Success or PasswordVerificationResult.SuccessRehashNeeded;
        }
        catch (FormatException)
        {
            // hash تالف أو مش بصيغة Identity.
            return false;
        }
    }
}
