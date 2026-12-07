using Microsoft.OpenApi.Any;
using Microsoft.OpenApi.Models;
using Rasid.Application.Common;
using Rasid.Application.DTOs.Auth;
using Swashbuckle.AspNetCore.SwaggerGen;

namespace Rasid.Api.Swagger;

/// <summary>أمثلة الطلبات والردود (الملحق أ في الـ Reference). قيم توضيحية بس، مش توكنات حقيقية.</summary>
public sealed class AuthExamplesSchemaFilter : ISchemaFilter
{
    private static readonly OpenApiObject UserExample = new()
    {
        ["id"] = new OpenApiString("3b1c2f7e-5a0e-4a53-9a77-0f3a1f0b6c11"),
        ["email"] = new OpenApiString("user@example.com"),
        ["role"] = new OpenApiString("User"),
        ["createdAt"] = new OpenApiString("2026-11-04T10:00:00Z"),
    };

    private static readonly IReadOnlyDictionary<Type, IOpenApiAny> Examples = new Dictionary<Type, IOpenApiAny>
    {
        [typeof(RegisterRequest)] = new OpenApiObject
        {
            ["email"] = new OpenApiString("user@example.com"),
            ["password"] = new OpenApiString("Passw0rdX"),
            ["displayName"] = new OpenApiString("أحمد"),
        },
        [typeof(LoginRequest)] = new OpenApiObject
        {
            ["email"] = new OpenApiString("user@example.com"),
            ["password"] = new OpenApiString("Passw0rdX"),
        },
        [typeof(RefreshRequest)] = new OpenApiObject
        {
            ["refreshToken"] = new OpenApiString("refresh-token-example"),
        },
        [typeof(LogoutRequest)] = new OpenApiObject
        {
            ["refreshToken"] = new OpenApiString("refresh-token-example"),
        },
        [typeof(UserDto)] = UserExample,
        [typeof(AuthResponse)] = new OpenApiObject
        {
            ["user"] = UserExample,
            ["accessToken"] = new OpenApiString("access-token-example"),
            ["refreshToken"] = new OpenApiString("refresh-token-example"),
            ["expiresInSeconds"] = new OpenApiInteger(900),
        },
        [typeof(TokenResponse)] = new OpenApiObject
        {
            ["accessToken"] = new OpenApiString("access-token-example"),
            ["refreshToken"] = new OpenApiString("refresh-token-example"),
            ["expiresInSeconds"] = new OpenApiInteger(900),
        },
        [typeof(ApiError)] = new OpenApiObject
        {
            ["code"] = new OpenApiString("validation_error"),
            ["message"] = new OpenApiString("المدخلات غير صالحة."),
            ["details"] = new OpenApiArray
            {
                new OpenApiObject
                {
                    ["field"] = new OpenApiString("email"),
                    ["message"] = new OpenApiString("الإيميل مطلوب."),
                },
            },
            ["traceId"] = new OpenApiString("00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01"),
        },
    };

    public void Apply(OpenApiSchema schema, SchemaFilterContext context)
    {
        if (Examples.TryGetValue(context.Type, out var example))
        {
            schema.Example = example;
        }
    }
}
