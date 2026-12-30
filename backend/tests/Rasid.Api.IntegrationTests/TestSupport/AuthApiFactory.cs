using Microsoft.AspNetCore.Hosting;
using Microsoft.AspNetCore.Mvc.Testing;
using Microsoft.AspNetCore.TestHost;
using Microsoft.Extensions.DependencyInjection;

namespace Rasid.Api.IntegrationTests.TestSupport;

/// <summary>
/// الـ API كامل على SQL Server حقيقي: بيشتغل بـ migrations وseed حسب البيئة اللي بتتحدد.
/// مفتاح الـ JWT بيتولّد وقت التشغيل (مش literal) عشان gitleaks.
/// </summary>
public sealed class AuthApiFactory : WebApplicationFactory<Program>
{
    public static readonly string SigningKey = new('k', 32);

    private readonly string _connectionString;
    private readonly string _environment;
    private readonly IReadOnlyDictionary<string, string?> _settings;

    static AuthApiFactory() => TestHostDefaults.DisableConfigReload();

    public AuthApiFactory(
        string connectionString,
        string environment = "Development",
        IReadOnlyDictionary<string, string?>? settings = null)
    {
        _connectionString = connectionString;
        _environment = environment;
        _settings = settings ?? new Dictionary<string, string?>();
    }

    protected override void ConfigureWebHost(IWebHostBuilder builder)
    {
        builder.UseEnvironment(_environment);
        builder.UseSetting("RASID_SQL_CONNECTION", _connectionString);
        builder.UseSetting("RASID_JWT_SIGNING_KEY", SigningKey);
        builder.UseSetting("Workers:Enabled", "false");

        // Tests share one client address; the rate limit tests turn this back on.
        builder.UseSetting("RateLimiting:Enabled", "false");
        builder.UseSetting("RASID_TREND_HMAC_CURRENT", TestTrendKeys.Version);
        builder.UseSetting("RASID_TREND_HMAC_KEYS", TestTrendKeys.Json);

        foreach (var (key, value) in _settings)
        {
            builder.UseSetting(key, value);
        }

        builder.ConfigureTestServices(services =>
        {
            // Controllers تجريبية (الـ probes بتاعة الصلاحيات) من مشروع الاختبارات.
            services.AddControllers().AddApplicationPart(typeof(AuthApiFactory).Assembly);
        });
    }
}
