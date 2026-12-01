using Rasid.Application;
using Rasid.Infrastructure;

namespace Rasid.Api.Extensions;

public static class RasidServiceCollectionExtensions
{
    public const string CorsPolicyName = "Rasid";

    /// <summary>المكان الوحيد في الـ Api اللي بيعرف Infrastructure (قاعدة المعمارية).</summary>
    public static IServiceCollection AddRasidServices(this IServiceCollection services, IConfiguration configuration)
    {
        services.AddApplication();
        services.AddInfrastructure();

        services.AddControllers();
        services.AddHealthChecks();
        services.AddRasidSwagger();
        services.AddRasidCors(configuration);

        return services;
    }

    private static IServiceCollection AddRasidCors(this IServiceCollection services, IConfiguration configuration)
    {
        var origins = (configuration["RASID_CORS_ORIGINS"] ?? string.Empty)
            .Split(',', StringSplitOptions.RemoveEmptyEntries | StringSplitOptions.TrimEntries);

        services.AddCors(options =>
        {
            options.AddPolicy(CorsPolicyName, policy =>
            {
                // لو مفيش origins متظبطة: مفيش أي origin مسموح (مفيش CORS headers).
                if (origins.Length > 0)
                {
                    policy.WithOrigins(origins)
                        .AllowAnyHeader()
                        .AllowAnyMethod()
                        .WithExposedHeaders("Retry-After", "X-Pending-Count");
                }
            });
        });

        return services;
    }
}
