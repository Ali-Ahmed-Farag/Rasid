using Microsoft.OpenApi.Models;
using Rasid.Api.Security;
using Swashbuckle.AspNetCore.SwaggerGen;

namespace Rasid.Api.Swagger;

/// <summary>Internal operations are secured by the service key, not by a user token.</summary>
public sealed class ServiceKeyOperationFilter : IOperationFilter
{
    public void Apply(OpenApiOperation operation, OperationFilterContext context)
    {
        if (context.ApiDescription.RelativePath?.StartsWith("internal/", StringComparison.OrdinalIgnoreCase) != true)
        {
            return;
        }

        var scheme = new OpenApiSecurityScheme
        {
            Reference = new OpenApiReference
            {
                Type = ReferenceType.SecurityScheme,
                Id = ServiceKeyAuthHandler.SchemeName,
            },
        };

        operation.Security = new List<OpenApiSecurityRequirement>
        {
            new() { { scheme, Array.Empty<string>() } },
        };
    }
}

/// <summary>Declares the service key scheme in the internal document only.</summary>
public sealed class ServiceKeyDocumentFilter : IDocumentFilter
{
    public void Apply(OpenApiDocument swaggerDoc, DocumentFilterContext context)
    {
        if (!swaggerDoc.Paths.Keys.Any(path => path.StartsWith("/internal/", StringComparison.OrdinalIgnoreCase)))
        {
            return;
        }

        swaggerDoc.Components.SecuritySchemes[ServiceKeyAuthHandler.SchemeName] = new OpenApiSecurityScheme
        {
            Type = SecuritySchemeType.ApiKey,
            In = ParameterLocation.Header,
            Name = ServiceKeyAuthHandler.HeaderName,
        };
    }
}
