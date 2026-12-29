using System.Text.Json.Serialization;
using Microsoft.AspNetCore.Authentication;
using Microsoft.AspNetCore.Mvc;
using Rasid.Api.HostedServices;
using Rasid.Api.Health;
using Rasid.Api.Middleware;
using Rasid.Api.Security;
using Rasid.Api.Services;
using Rasid.Application;
using Rasid.Application.Common;
using Rasid.Application.Interfaces;
using Rasid.Application.Localization;
using Rasid.Application.Options;
using Rasid.Infrastructure;

namespace Rasid.Api.Extensions;

public static class RasidServiceCollectionExtensions
{
    public const string CorsPolicyName = "Rasid";

    /// <summary>The only place in Api that references Infrastructure (architecture rule).</summary>
    public static IServiceCollection AddRasidServices(this IServiceCollection services, IConfiguration configuration)
    {
        services.AddApplication();
        services.AddInfrastructure();

        services.AddOptions<SeedOptions>().Configure<IConfiguration>(ConfigureSeedOptions);
        services.AddOptions<ScanOptions>().Configure<IConfiguration>(ConfigureScanOptions);
        services.AddOptions<AiOptions>().Configure<IConfiguration>(ConfigureAiOptions);
        services.AddOptions<ImageOptions>().Configure<IConfiguration>(ConfigureImageOptions);
        services.AddOptions<PiiOptions>().Configure<IConfiguration>(ConfigurePiiOptions);

        services.AddOptions<InternalAuthOptions>().Configure<IConfiguration>(ConfigureInternalAuthOptions);
        services.AddOptions<TrendOptions>().Configure<IConfiguration>(ConfigureTrendOptions);

        // D7: الـ Workers بتتقفل في الاختبارات بـ Workers:Enabled=false.
        if (configuration.GetValue("Workers:Enabled", true))
        {
            services.AddHostedService<ScanWorker>();
            services.AddHostedService<ScanSweeper>();
            services.AddHostedService<JobScavenger>();
            services.AddHostedService<AiHealthProbe>();
            services.AddHostedService<AlertPublisher>();
        }

        services.AddHttpContextAccessor();
        services.AddScoped<ICurrentUser, CurrentUser>();
        services.AddRasidJwt();

        // /internal/* only: controllers opt in with AuthenticationSchemes.
        services.AddSingleton<ServiceKeyFailureThrottle>();
        services.AddAuthentication()
            .AddScheme<AuthenticationSchemeOptions, ServiceKeyAuthHandler>(ServiceKeyAuthHandler.SchemeName, null);
        services.AddRasidAuthorization();
        services.AddRasidRateLimiting();

        services
            .AddControllers(options =>
            {
                // Let missing values reach FluentValidation so messages are localized.
                options.SuppressImplicitRequiredAttributeForNonNullableReferenceTypes = true;
            })
            .AddJsonOptions(options =>
            {
                // Enums are serialized and parsed by name (e.g., "Text", "Pending", "Dangerous").
                options.JsonSerializerOptions.Converters.Add(new JsonStringEnumConverter());
            })
            .ConfigureApiBehaviorOptions(options => options.InvalidModelStateResponseFactory = InvalidModelStateResponse);

        services.AddHealthChecks()
            .AddCheck<DatabaseReadyHealthCheck>("database", tags: new[] { "ready" });

        services.AddRasidSwagger();
        services.AddRasidCors(configuration);

        return services;
    }

    private static void ConfigureSeedOptions(SeedOptions options, IConfiguration configuration)
    {
        configuration.GetSection(SeedOptions.SectionName).Bind(options);

        options.AdminEmail = configuration["RASID_SEED_ADMIN_EMAIL"] ?? options.AdminEmail;
        options.AdminPassword = configuration["RASID_SEED_ADMIN_PASSWORD"] ?? options.AdminPassword;
        options.DevPassword = configuration["RASID_SEED_DEV_PASSWORD"] ?? options.DevPassword;
    }

    private static void ConfigureScanOptions(ScanOptions options, IConfiguration configuration)
    {
        configuration.GetSection(ScanOptions.SectionName).Bind(options);

        if (int.TryParse(configuration["RASID_SCAN_DEADLINE_TEXT_S"], out var textSeconds))
        {
            options.DeadlineTextSeconds = textSeconds;
        }

        if (int.TryParse(configuration["RASID_SCAN_DEADLINE_IMAGE_S"], out var imageSeconds))
        {
            options.DeadlineImageSeconds = imageSeconds;
        }
    }

    private static void ConfigureAiOptions(AiOptions options, IConfiguration configuration)
    {
        configuration.GetSection(AiOptions.SectionName).Bind(options);

        options.BaseUrl = configuration["RASID_AI_BASE_URL"] ?? options.BaseUrl;
        options.ServiceKey = configuration["RASID_AI_SERVICE_KEY"] ?? options.ServiceKey;

        if (int.TryParse(configuration["RASID_AI_TIMEOUT_TEXT_S"], out var textSeconds))
        {
            options.TimeoutTextSeconds = textSeconds;
        }

        if (int.TryParse(configuration["RASID_AI_TIMEOUT_IMAGE_S"], out var imageSeconds))
        {
            options.TimeoutImageSeconds = imageSeconds;
        }
    }

    private static void ConfigureInternalAuthOptions(InternalAuthOptions options, IConfiguration configuration)
    {
        configuration.GetSection(InternalAuthOptions.SectionName).Bind(options);

        options.ServiceKey = configuration["RASID_INTERNAL_SERVICE_KEY"] ?? options.ServiceKey;
    }

    private static void ConfigureTrendOptions(TrendOptions options, IConfiguration configuration)
    {
        configuration.GetSection(TrendOptions.SectionName).Bind(options);

        options.HmacCurrent = configuration["RASID_TREND_HMAC_CURRENT"] ?? options.HmacCurrent;

        var minK = configuration["RASID_TRENDS_MIN_K"];
        if (!string.IsNullOrWhiteSpace(minK))
        {
            // Not a number gives 0, which stops the startup instead of falling back silently.
            options.MinK = int.TryParse(minK, out var value) ? value : 0;
        }

        var keys = configuration["RASID_TREND_HMAC_KEYS"];
        if (!string.IsNullOrWhiteSpace(keys))
        {
            options.HmacKeys = TrendOptions.ParseKeys(keys);
        }
    }

    private static void ConfigureImageOptions(ImageOptions options, IConfiguration configuration)
    {
        configuration.GetSection(ImageOptions.SectionName).Bind(options);

        var tempDir = configuration["RASID_TEMP_DIR"];
        if (!string.IsNullOrWhiteSpace(tempDir))
        {
            options.TempDir = tempDir;
        }
    }

    private static void ConfigurePiiOptions(PiiOptions options, IConfiguration configuration)
    {
        configuration.GetSection(PiiOptions.SectionName).Bind(options);

        options.PatternsPath = FromAppFolder(configuration["RASID_PII_PATTERNS_PATH"] ?? options.PatternsPath);
        options.CasesPath = FromAppFolder(configuration["RASID_PII_CASES_PATH"] ?? options.CasesPath);
    }

    // A relative path is relative to the application folder: the current directory depends on the host.
    private static string FromAppFolder(string path) =>
        string.IsNullOrWhiteSpace(path) ? path : Path.GetFullPath(path, AppContext.BaseDirectory);

    /// <summary>Malformed JSON or empty body: unified error shape without internal details, localized.</summary>
    private static IActionResult InvalidModelStateResponse(ActionContext context)
    {
        var invalidValue = Messages.Get(MessageKeys.Validation.InvalidValue);

        var details = context.ModelState
            .Where(entry => entry.Value?.Errors.Count > 0)
            .Select(entry => new ApiErrorDetail(NormalizeField(entry.Key), invalidValue))
            .ToArray();

        var error = new ApiError(
            ErrorCodes.ValidationError,
            Messages.Get(ErrorCodes.ValidationError),
            details,
            ApiErrorResponse.TraceIdFor(context.HttpContext));

        return new ContentResult
        {
            StatusCode = StatusCodes.Status400BadRequest,
            ContentType = "application/json; charset=utf-8",
            Content = ApiErrorResponse.Serialize(error),
        };
    }

    private static string NormalizeField(string key)
    {
        var name = key.StartsWith("$.", StringComparison.Ordinal) ? key[2..] : key;

        return string.IsNullOrEmpty(name) ? "body" : char.ToLowerInvariant(name[0]) + name[1..];
    }

    private static IServiceCollection AddRasidCors(this IServiceCollection services, IConfiguration configuration)
    {
        var origins = (configuration["RASID_CORS_ORIGINS"] ?? string.Empty)
            .Split(',', StringSplitOptions.RemoveEmptyEntries | StringSplitOptions.TrimEntries);

        services.AddCors(options =>
        {
            options.AddPolicy(CorsPolicyName, policy =>
            {
                if (origins.Length > 0)
                {
                    policy.WithOrigins(origins)
                        .AllowAnyHeader()
                        .AllowAnyMethod()
                        .WithExposedHeaders("Retry-After", "X-Pending-Count", "Content-Language");
                }
            });
        });

        return services;
    }
}
