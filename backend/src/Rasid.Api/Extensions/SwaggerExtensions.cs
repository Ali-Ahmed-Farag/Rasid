using Microsoft.OpenApi.Models;
using Rasid.Api.Swagger;

namespace Rasid.Api.Extensions;

public static class SwaggerExtensions
{
    public const string PublicDoc = "v1";
    public const string InternalDoc = "internal";

    public static IServiceCollection AddRasidSwagger(this IServiceCollection services)
    {
        services.AddEndpointsApiExplorer();
        services.AddSwaggerGen(options =>
        {
            options.SwaggerDoc(PublicDoc, new OpenApiInfo { Title = "Rasid API", Version = "1.0.0" });
            options.SwaggerDoc(InternalDoc, new OpenApiInfo { Title = "Rasid Internal API", Version = "1.0.0" });

            // v1 للعملاء من غير /internal، و internal وثيقة منفصلة.
            options.DocInclusionPredicate((docName, api) =>
            {
                var isInternal = IsInternalPath(api.RelativePath);
                return docName == InternalDoc ? isInternal : !isInternal;
            });

            options.AddSecurityDefinition("Bearer", new OpenApiSecurityScheme
            {
                Type = SecuritySchemeType.Http,
                Scheme = "bearer",
                BearerFormat = "JWT",
                In = ParameterLocation.Header,
                Description = "الـ access token من /api/auth/login أو /api/auth/register.",
            });

            options.OperationFilter<BearerSecurityOperationFilter>();
            options.OperationFilter<AcceptLanguageOperationFilter>();
            options.OperationFilter<ImageUploadOperationFilter>();
            options.SchemaFilter<ApiExamplesSchemaFilter>();
            options.OperationFilter<RateLimitOperationFilter>();

            // After the Bearer filter: internal operations replace its requirement.
            options.OperationFilter<ServiceKeyOperationFilter>();
            options.DocumentFilter<ServiceKeyDocumentFilter>();
        });

        return services;
    }

    public static WebApplication UseRasidSwagger(this WebApplication app)
    {
        app.UseSwagger();
        app.UseSwaggerUI(options =>
        {
            options.SwaggerEndpoint($"/swagger/{PublicDoc}/swagger.json", "Rasid API v1");
            options.SwaggerEndpoint($"/swagger/{InternalDoc}/swagger.json", "Rasid Internal");
        });

        return app;
    }

    private static bool IsInternalPath(string? relativePath) =>
        relativePath is not null
        && (relativePath.Equals("internal", StringComparison.OrdinalIgnoreCase)
            || relativePath.StartsWith("internal/", StringComparison.OrdinalIgnoreCase));
}
