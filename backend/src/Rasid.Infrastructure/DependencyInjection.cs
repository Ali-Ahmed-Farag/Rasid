using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;
using Rasid.Application.Interfaces;
using Rasid.Infrastructure.Persistence;
using Rasid.Infrastructure.Services;

namespace Rasid.Infrastructure;

public static class DependencyInjection
{
    public static IServiceCollection AddInfrastructure(this IServiceCollection services)
    {
        // الـ connection string بيتقرا وقت إنشاء الـ DbContext (من الـ IConfiguration النهائي)
        // مش وقت التسجيل، عشان الاختبارات تقدر تحقنه من برّه.
        services.AddDbContext<AppDbContext>((provider, options) =>
        {
            var configuration = provider.GetRequiredService<IConfiguration>();
            var connectionString = configuration["RASID_SQL_CONNECTION"] ?? configuration.GetConnectionString("Default");

            if (string.IsNullOrWhiteSpace(connectionString))
            {
                throw new InvalidOperationException("The SQL connection string is not configured (RASID_SQL_CONNECTION).");
            }

            options.UseSqlServer(connectionString);
        });

        services.AddScoped<IAppDbContext>(provider => provider.GetRequiredService<AppDbContext>());

        services.AddSingleton<IClock, SystemClock>();
        services.AddSingleton<IPasswordService, PasswordService>();
        services.AddSingleton<ITokenService, JwtTokenService>();

        services.AddScoped<DbSeeder>();

        return services;
    }
}
