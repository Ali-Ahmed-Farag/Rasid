using System.Collections.Concurrent;
using Rasid.Api.IntegrationTests.Fixtures;
using Rasid.Application.Interfaces;
using Rasid.Application.Options;
using Rasid.Application.Services;
using Rasid.Application.Validators;
using Rasid.Infrastructure.Persistence;
using Rasid.Infrastructure.Services;

namespace Rasid.Api.IntegrationTests.TestSupport;

/// <summary>
/// كل NewRequest بيعمل AppDbContext وAuthService جداد (زي request حقيقي منفصل)
/// على نفس قاعدة SQL Server، بالخدمات الحقيقية (JWT وكلمة السر والـ validators).
/// </summary>
public sealed class AuthHarness : IAsyncDisposable
{
    private readonly string _connectionString;
    private readonly ConcurrentQueue<AppDbContext> _contexts = new();

    public AuthHarness(string connectionString)
    {
        _connectionString = connectionString;

        Clock = new FakeClock(new DateTime(2026, 12, 2, 10, 0, 0, DateTimeKind.Utc));

        // مفتاح الاختبار بيتولّد وقت التشغيل (مش literal) عشان gitleaks.
        var options = Microsoft.Extensions.Options.Options.Create(new JwtOptions { SigningKey = new string('k', 32) });

        Tokens = new JwtTokenService(options, Clock);
        Passwords = new PasswordService();
    }

    public FakeClock Clock { get; }

    public ITokenService Tokens { get; }

    public IPasswordService Passwords { get; }

    public AuthService NewService(Guid? currentUserId = null)
    {
        var db = NewDb();
        var currentUser = new TestCurrentUser { UserId = currentUserId };

        return new AuthService(
            db,
            Tokens,
            Passwords,
            Clock,
            currentUser,
            new AuditLogger(db, Clock),
            new RegisterRequestValidator(),
            new LoginRequestValidator(),
            new RefreshRequestValidator(),
            new LogoutRequestValidator());
    }

    public AuditLogger NewAuditLogger() => new(NewDb(), Clock);

    public AppDbContext NewDb()
    {
        var db = SqlServerFixture.CreateContext(_connectionString);
        _contexts.Enqueue(db);
        return db;
    }

    public async ValueTask DisposeAsync()
    {
        foreach (var context in _contexts)
        {
            await context.DisposeAsync();
        }
    }
}
