using FluentValidation;
using Microsoft.EntityFrameworkCore;
using Rasid.Application.Common;
using Rasid.Application.Common.Exceptions;
using Rasid.Application.DTOs.Auth;
using Rasid.Application.Interfaces;
using Rasid.Application.Localization;
using Rasid.Application.Validators;
using Rasid.Domain.Entities;
using Rasid.Domain.Enums;

namespace Rasid.Application.Services;

/// <summary>
/// التسجيل والدخول والتدوير والخروج (BD-70..75). عمدًا من غير logger: ممنوع أي رمز
/// أو كلمة سر تظهر في أي log (BD-84)، وفيه اختبار معماري بيمنع ده.
/// </summary>
public sealed class AuthService : IAuthService
{
    // الرسائل بتتقرا وقت الرمي (مش ثابتة) عشان تطلع بلغة الـ request الحالي (D1/D2).
    private static string InvalidCredentials => Messages.Get(MessageKeys.Auth.InvalidCredentials);

    private static string SessionExpired => Messages.Get(MessageKeys.Auth.SessionExpired);

    private static string LoginRequired => Messages.Get(ErrorCodes.Unauthorized);

    private static string EmailTaken => Messages.Get(MessageKeys.Auth.EmailTaken);

    private const int MaxRevocationAttempts = 3;

    private readonly IAppDbContext _db;
    private readonly ITokenService _tokens;
    private readonly IPasswordService _passwords;
    private readonly IClock _clock;
    private readonly ICurrentUser _currentUser;
    private readonly IAuditLogger _audit;
    private readonly IValidator<RegisterRequest> _registerValidator;
    private readonly IValidator<LoginRequest> _loginValidator;
    private readonly IValidator<RefreshRequest> _refreshValidator;
    private readonly IValidator<LogoutRequest> _logoutValidator;

    public AuthService(
        IAppDbContext db,
        ITokenService tokens,
        IPasswordService passwords,
        IClock clock,
        ICurrentUser currentUser,
        IAuditLogger audit,
        IValidator<RegisterRequest> registerValidator,
        IValidator<LoginRequest> loginValidator,
        IValidator<RefreshRequest> refreshValidator,
        IValidator<LogoutRequest> logoutValidator)
    {
        _db = db;
        _tokens = tokens;
        _passwords = passwords;
        _clock = clock;
        _currentUser = currentUser;
        _audit = audit;
        _registerValidator = registerValidator;
        _loginValidator = loginValidator;
        _refreshValidator = refreshValidator;
        _logoutValidator = logoutValidator;
    }

    // ---------- register ----------

    public async Task<AuthResponse> RegisterAsync(RegisterRequest request, CancellationToken cancellationToken = default)
    {
        _registerValidator.EnsureValid(request);

        var email = User.NormalizeEmail(request.Email);

        if (await EmailExistsAsync(email, cancellationToken))
        {
            throw new ConflictException(EmailTaken);
        }

        var now = _clock.UtcNow;
        var user = User.Create(email, request.DisplayName, _passwords.Hash(request.Password), now);
        var session = StartSession(user, now);

        _db.Users.Add(user);

        try
        {
            await _db.SaveChangesAsync(cancellationToken);
        }
        catch (DbUpdateException)
        {
            // تسجيلين متوازيين بنفس الإيميل: الفهرس الفريد بيرفض التاني.
            _db.ChangeTracker.Clear();

            if (await EmailExistsAsync(email, cancellationToken))
            {
                throw new ConflictException(EmailTaken);
            }

            throw;
        }

        return new AuthResponse(ToDto(user), session.AccessToken, session.RefreshToken, _tokens.AccessTokenLifetimeSeconds);
    }

    // ---------- login ----------

    public async Task<AuthResponse> LoginAsync(LoginRequest request, CancellationToken cancellationToken = default)
    {
        _loginValidator.EnsureValid(request);

        var email = User.NormalizeEmail(request.Email);
        var user = await _db.Users.FirstOrDefaultAsync(u => u.Email == email, cancellationToken);

        // رسالة واحدة لكل الحالات (إيميل مش موجود / كلمة سر غلط / حساب معطّل).
        if (user is null
            || user.Status != UserStatus.Active
            || !_passwords.Verify(user.PasswordHash, request.Password))
        {
            throw new UnauthorizedException(InvalidCredentials);
        }

        var session = StartSession(user, _clock.UtcNow);

        await _db.SaveChangesAsync(cancellationToken);

        return new AuthResponse(ToDto(user), session.AccessToken, session.RefreshToken, _tokens.AccessTokenLifetimeSeconds);
    }

    // ---------- refresh ----------

    public async Task<TokenResponse> RefreshAsync(RefreshRequest request, CancellationToken cancellationToken = default)
    {
        _refreshValidator.EnsureValid(request);

        var hash = _tokens.Hash(request.RefreshToken);
        var current = await _db.RefreshTokens.FirstOrDefaultAsync(t => t.TokenHash == hash, cancellationToken);

        if (current is null)
        {
            throw new UnauthorizedException(SessionExpired);
        }

        // رمز ملغي أو اتدوّر قبل كده = إعادة استخدام: نبطّل كل جلسات المستخدم (BD-72).
        if (current.IsRevoked)
        {
            await RevokeAllSessionsAsync(current.UserId, cancellationToken);
            throw new UnauthorizedException(SessionExpired);
        }

        var now = _clock.UtcNow;

        if (current.IsExpired(now))
        {
            throw new UnauthorizedException(SessionExpired);
        }

        var user = await _db.Users.FirstOrDefaultAsync(u => u.Id == current.UserId, cancellationToken);

        if (user is null || user.Status != UserStatus.Active)
        {
            throw new UnauthorizedException(SessionExpired);
        }

        var rawNext = _tokens.GenerateRefreshToken();
        var next = RefreshToken.Create(user.Id, current.SessionId, _tokens.Hash(rawNext), current.DeviceId, now);

        current.Revoke(now, next.Id);
        _db.RefreshTokens.Add(next);

        try
        {
            await _db.SaveChangesAsync(cancellationToken);
        }
        catch (DbUpdateConcurrencyException)
        {
            // طلب تاني استخدم نفس الرمز في نفس اللحظة: تعامل معاه كإعادة استخدام.
            await RevokeAllSessionsAsync(user.Id, cancellationToken);
            throw new UnauthorizedException(SessionExpired);
        }

        return new TokenResponse(
            _tokens.CreateAccessToken(user, current.SessionId),
            rawNext,
            _tokens.AccessTokenLifetimeSeconds);
    }

    // ---------- logout ----------

    public async Task LogoutAsync(LogoutRequest request, CancellationToken cancellationToken = default)
    {
        _logoutValidator.EnsureValid(request);

        var userId = RequireUserId();
        var hash = _tokens.Hash(request.RefreshToken);

        // الرمز لازم يخص المستخدم الحالي، ولو مش موجود أو بتاع حد تاني: مفيش حاجة تحصل (idempotent، من غير كشف).
        var token = await _db.RefreshTokens
            .AsNoTracking()
            .FirstOrDefaultAsync(t => t.TokenHash == hash && t.UserId == userId, cancellationToken);

        if (token is null)
        {
            return;
        }

        if (request.DeviceId is { } deviceId)
        {
            await RemoveDeviceAsync(userId, deviceId, cancellationToken);
        }

        await RevokeSessionAsync(userId, token.SessionId, cancellationToken);
    }

    // Only the user's own device, so it stops receiving pushes after sign-out.
    private async Task RemoveDeviceAsync(Guid userId, Guid deviceId, CancellationToken cancellationToken)
    {
        var device = await _db.Devices
            .FirstOrDefaultAsync(d => d.Id == deviceId && d.UserId == userId, cancellationToken);

        if (device is null)
        {
            return;
        }

        _db.Devices.Remove(device);

        try
        {
            await _db.SaveChangesAsync(cancellationToken);
        }
        catch (DbUpdateConcurrencyException)
        {
            // Already removed, or moved to another user: nothing left to do.
            _db.ChangeTracker.Clear();
        }
    }

    // ---------- me ----------

    public async Task<UserDto> GetMeAsync(CancellationToken cancellationToken = default)
    {
        var userId = RequireUserId();

        var user = await _db.Users.AsNoTracking().FirstOrDefaultAsync(u => u.Id == userId, cancellationToken);

        if (user is null || user.Status != UserStatus.Active)
        {
            throw new UnauthorizedException(SessionExpired);
        }

        return ToDto(user);
    }

    // ---------- helpers ----------

    private Guid RequireUserId() => _currentUser.UserId ?? throw new UnauthorizedException(LoginRequired);

    private Task<bool> EmailExistsAsync(string email, CancellationToken cancellationToken) =>
        _db.Users.AnyAsync(u => u.Email == email, cancellationToken);

    private static UserDto ToDto(User user) =>
        new(user.Id, user.Email, user.Role.ToString(), user.CreatedAt);

    /// <summary>جلسة جديدة: SessionId جديد ورمز refresh (بنخزن الـ hash بس) وaccess token.</summary>
    private (string RefreshToken, string AccessToken) StartSession(User user, DateTime now)
    {
        var sessionId = Guid.NewGuid();
        var raw = _tokens.GenerateRefreshToken();

        _db.RefreshTokens.Add(RefreshToken.Create(user.Id, sessionId, _tokens.Hash(raw), null, now));

        return (raw, _tokens.CreateAccessToken(user, sessionId));
    }

    private async Task RevokeSessionAsync(Guid userId, Guid sessionId, CancellationToken cancellationToken)
    {
        for (var attempt = 1; ; attempt++)
        {
            _db.ChangeTracker.Clear();

            var now = _clock.UtcNow;
            var active = await _db.RefreshTokens
                .Where(t => t.UserId == userId && t.SessionId == sessionId && t.RevokedAt == null)
                .ToListAsync(cancellationToken);

            foreach (var token in active)
            {
                token.Revoke(now);
            }

            try
            {
                await _db.SaveChangesAsync(cancellationToken);
                return;
            }
            catch (DbUpdateConcurrencyException) when (attempt < MaxRevocationAttempts)
            {
                // رمز اتدوّر في نفس اللحظة: نعيد القراءة ونبطّل الجديد كمان.
            }
        }
    }

    /// <summary>إبطال كل جلسات المستخدم + auth.refresh_reuse في نفس الحفظ.</summary>
    private async Task RevokeAllSessionsAsync(Guid userId, CancellationToken cancellationToken)
    {
        for (var attempt = 1; ; attempt++)
        {
            _db.ChangeTracker.Clear();

            var now = _clock.UtcNow;
            var active = await _db.RefreshTokens
                .Where(t => t.UserId == userId && t.RevokedAt == null)
                .ToListAsync(cancellationToken);

            foreach (var token in active)
            {
                token.Revoke(now);
            }

            try
            {
                await _audit.LogAsync(userId, AuditActions.AuthRefreshReuse, "User", userId.ToString(), cancellationToken);
                return;
            }
            catch (DbUpdateConcurrencyException) when (attempt < MaxRevocationAttempts)
            {
                // التكرار بيبدأ بـ ChangeTracker.Clear فمفيش سجل audit مكرر.
            }
        }
    }
}
