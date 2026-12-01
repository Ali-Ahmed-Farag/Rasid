using System.Diagnostics;

namespace Rasid.Api.Middleware;

/// <summary>
/// لوج واحد لكل طلب بالحقول المسموحة بس: route (الـ pattern مش المسار الفعلي) وstatus وdurationMs وtraceId.
/// ما بيسجلش أي query أو header أو body.
/// </summary>
public sealed class RequestLoggingMiddleware
{
    private readonly RequestDelegate _next;
    private readonly ILogger<RequestLoggingMiddleware> _logger;

    public RequestLoggingMiddleware(RequestDelegate next, ILogger<RequestLoggingMiddleware> logger)
    {
        _next = next;
        _logger = logger;
    }

    public async Task InvokeAsync(HttpContext context)
    {
        var stopwatch = Stopwatch.StartNew();

        try
        {
            await _next(context);
        }
        finally
        {
            stopwatch.Stop();

            var route = (context.GetEndpoint() as RouteEndpoint)?.RoutePattern.RawText ?? "unmatched";
            var traceId = Activity.Current?.Id ?? context.TraceIdentifier;

            _logger.LogInformation(
                "HTTP {Route} {Status} {DurationMs}ms traceId={TraceId}",
                route,
                context.Response.StatusCode,
                stopwatch.ElapsedMilliseconds,
                traceId);
        }
    }
}
