using System.Diagnostics;
using System.Text.Encodings.Web;
using System.Text.Json;
using System.Text.Json.Serialization;
using Rasid.Application.Common;

namespace Rasid.Api.Middleware;

/// <summary>كتابة جسم الخطأ الموحد { code, message, details?, traceId? } من خارج الـ exceptions (401 و403 و400 بتاع الـ binding).</summary>
public static class ApiErrorResponse
{
    private static readonly JsonSerializerOptions JsonOptions = new(JsonSerializerDefaults.Web)
    {
        DefaultIgnoreCondition = JsonIgnoreCondition.WhenWritingNull,
        Encoder = JavaScriptEncoder.UnsafeRelaxedJsonEscaping,
    };

    public static string TraceIdFor(HttpContext context) => Activity.Current?.Id ?? context.TraceIdentifier;

    public static string Serialize(ApiError error) => JsonSerializer.Serialize(error, JsonOptions);

    public static async Task WriteAsync(HttpContext context, int status, string code, string message)
    {
        var error = new ApiError(code, message, null, TraceIdFor(context));

        context.Response.StatusCode = status;
        context.Response.ContentType = "application/json; charset=utf-8";

        await context.Response.WriteAsync(Serialize(error));
    }
}
