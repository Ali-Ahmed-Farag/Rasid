using Microsoft.OpenApi.Models;
using Rasid.Api.Extensions;
using Rasid.Application.Common;
using Swashbuckle.AspNetCore.SwaggerGen;

namespace Rasid.Api.Swagger;

/// <summary>Documents the 429 reply on every endpoint that has a rate limit.</summary>
public sealed class RateLimitOperationFilter : IOperationFilter
{
    public void Apply(OpenApiOperation operation, OperationFilterContext context)
    {
        if (!context.ApiDescription.ActionDescriptor.EndpointMetadata.OfType<RateLimitAttribute>().Any())
        {
            return;
        }

        operation.Responses["429"] = new OpenApiResponse
        {
            Description = "Too Many Requests",
            Headers = new Dictionary<string, OpenApiHeader>
            {
                ["Retry-After"] = new()
                {
                    Description = "Seconds to wait before trying again.",
                    Schema = new OpenApiSchema { Type = "integer" },
                },
            },
            Content = new Dictionary<string, OpenApiMediaType>
            {
                ["application/json"] = new()
                {
                    Schema = context.SchemaGenerator.GenerateSchema(typeof(ApiError), context.SchemaRepository),
                },
            },
        };
    }
}
