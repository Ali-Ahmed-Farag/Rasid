using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Options;
using Rasid.Application.Interfaces;
using Rasid.Application.Options;
using Rasid.Application.Services;
using Rasid.Domain.Entities;
using Rasid.Domain.Enums;

namespace Rasid.Infrastructure.Persistence;

/// <summary>
/// أول Admin (لو مفيش Admin) وحسابات التطوير. idempotent. الاستدعاء بيقرر الأمان:
/// ما بيتنفذش في Production، وحسابات التطوير في Development بس.
/// </summary>
public sealed class DbSeeder
{
    private readonly IAppDbContext _db;
    private readonly IPasswordService _passwords;
    private readonly IClock _clock;
    private readonly SeedOptions _options;

    public DbSeeder(IAppDbContext db, IPasswordService passwords, IClock clock, IOptions<SeedOptions> options)
    {
        _db = db;
        _passwords = passwords;
        _clock = clock;
        _options = options.Value;
    }

    public async Task SeedAsync(bool includeDevAccounts, CancellationToken cancellationToken = default)
    {
        if (!string.IsNullOrWhiteSpace(_options.AdminEmail)
            && !string.IsNullOrWhiteSpace(_options.AdminPassword)
            && !await _db.Users.AnyAsync(u => u.Role == UserRole.Admin, cancellationToken))
        {
            RequireValidPassword(_options.AdminPassword, "admin");
            await AddIfMissingAsync(_options.AdminEmail, "Admin", _options.AdminPassword, UserRole.Admin, cancellationToken);
        }

        if (includeDevAccounts && !string.IsNullOrWhiteSpace(_options.DevPassword))
        {
            RequireValidPassword(_options.DevPassword, "development");
            await AddIfMissingAsync("user@rasid.local", "Dev User", _options.DevPassword, UserRole.User, cancellationToken);
            await AddIfMissingAsync("reviewer@rasid.local", "Dev Reviewer", _options.DevPassword, UserRole.Reviewer, cancellationToken);
        }

        await _db.SaveChangesAsync(cancellationToken);
    }

    // الرسالة من غير كلمة السر نفسها.
    private static void RequireValidPassword(string password, string which)
    {
        if (!PasswordPolicy.IsValid(password))
        {
            throw new InvalidOperationException($"The {which} seed password does not meet the password policy.");
        }
    }

    private async Task AddIfMissingAsync(
        string email,
        string displayName,
        string password,
        UserRole role,
        CancellationToken cancellationToken)
    {
        var normalized = User.NormalizeEmail(email);

        if (await _db.Users.AnyAsync(u => u.Email == normalized, cancellationToken))
        {
            return;
        }

        _db.Users.Add(User.CreateWithRole(normalized, displayName, _passwords.Hash(password), role, _clock.UtcNow));
    }
}
