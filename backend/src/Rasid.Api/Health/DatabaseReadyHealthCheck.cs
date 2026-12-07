using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Diagnostics.HealthChecks;
using Rasid.Application.Interfaces;

namespace Rasid.Api.Health;

/// <summary>الـ DB متصلة والـ migrations كلها متطبقة. الرسائل عامة (مفيش تفاصيل اتصال).</summary>
public sealed class DatabaseReadyHealthCheck : IHealthCheck
{
    private readonly IAppDbContext _db;

    public DatabaseReadyHealthCheck(IAppDbContext db)
    {
        _db = db;
    }

    public async Task<HealthCheckResult> CheckHealthAsync(
        HealthCheckContext context,
        CancellationToken cancellationToken = default)
    {
        try
        {
            if (!await _db.Database.CanConnectAsync(cancellationToken))
            {
                return HealthCheckResult.Unhealthy("The database is unreachable.");
            }

            var pending = await _db.Database.GetPendingMigrationsAsync(cancellationToken);

            return pending.Any()
                ? HealthCheckResult.Unhealthy("The database has pending migrations.")
                : HealthCheckResult.Healthy();
        }
        catch (Exception)
        {
            return HealthCheckResult.Unhealthy("The database check failed.");
        }
    }
}
