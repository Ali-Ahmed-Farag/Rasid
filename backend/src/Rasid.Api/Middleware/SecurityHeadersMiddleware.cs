namespace Rasid.Api.Middleware;

/// <summary>
/// هيدرز الأمان: nosniff وno-referrer وX-Frame-Options على كل الردود، وno-store على الفحوصات وعلى /api/auth
/// (ردود الدخول والتجديد فيها توكنات). HSTS في Production بس، عشان المتصفح ما يثبتش HTTPS على localhost.
/// </summary>
public sealed class SecurityHeadersMiddleware
{
    private const string HstsValue = "max-age=31536000";

    private readonly RequestDelegate _next;
    private readonly bool _sendHsts;

    public SecurityHeadersMiddleware(RequestDelegate next, IHostEnvironment environment)
    {
        _next = next;
        _sendHsts = environment.IsProduction();
    }

    public Task InvokeAsync(HttpContext context)
    {
        context.Response.OnStarting(() =>
        {
            var headers = context.Response.Headers;
            headers["X-Content-Type-Options"] = "nosniff";
            headers["Referrer-Policy"] = "no-referrer";
            headers["X-Frame-Options"] = "DENY";

            if (_sendHsts)
            {
                headers["Strict-Transport-Security"] = HstsValue;
            }

            if (context.Request.Path.StartsWithSegments("/api/scans")
                || context.Request.Path.StartsWithSegments("/api/auth"))
            {
                headers["Cache-Control"] = "no-store";
            }

            return Task.CompletedTask;
        });

        return _next(context);
    }
}
