using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Options;
using Rasid.Application.Interfaces;
using Rasid.Application.Options;
using Rasid.Infrastructure.Ai;
using Rasid.Infrastructure.Images;
using Rasid.Infrastructure.Persistence;
using Rasid.Infrastructure.Pii;
using Rasid.Infrastructure.Push;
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
        services.AddSingleton<IImageInspector, ImageInspector>();
        services.AddSingleton<ITempFileStore, TempFileStore>();
        services.AddSingleton<IDedupKeyService, DedupKeyService>();
        services.AddSingleton<IDomainExtractor, DomainExtractor>();
        services.AddSingleton<IPushSender, FcmPushSender>();

        // الـ patterns بتتحمّل مرة واحدة (singleton). فشل التحميل بيظهر IsLoaded=false (D13).
        services.AddSingleton<PiiPatternsProvider>();
        services.AddSingleton<IPiiPatternsProvider>(provider => provider.GetRequiredService<PiiPatternsProvider>());

        // factory صريحة: الـ Scrubber ليه constructor تاني للاختبارات، فمنسيبش الـ DI يختار.
        services.AddSingleton<IScrubber>(provider => new Scrubber(provider.GetRequiredService<PiiPatternsProvider>()));

        // المهلة بتتحدد لكل نداء (في AiGateway) حسب الوقت المتبقي للـ deadline، فمهلة الـ HttpClient نفسها مفتوحة.
        services.AddHttpClient<IAiGateway, AiGateway>((provider, client) =>
        {
            var options = provider.GetRequiredService<IOptions<AiOptions>>().Value;

            client.BaseAddress = new Uri(options.BaseUrl.TrimEnd('/') + "/");
            client.Timeout = Timeout.InfiniteTimeSpan;
        });

        services.AddScoped<IScanJobClaimer, ScanJobClaimer>();
        services.AddScoped<IScanCompletionService, ScanCompletionService>();
        services.AddScoped<IScanCanceller, ScanCanceller>();

        services.AddScoped<DbSeeder>();

        return services;
    }
}
