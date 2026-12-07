namespace Rasid.Api.Middleware;

/// <summary>
/// هيدرز الأمان: nosniff وno-referrer على كل الردود، وno-store على الفحوصات وعلى /api/auth
/// (ردود الدخول والتجديد فيها توكنات). HSTS على الـ VPS بيتعمل عند الـ reverse proxy مش هنا.
/// </summary>
public sealed class SecurityHeadersMiddleware
{
    private readonly RequestDelegate _next;

    public SecurityHeadersMiddleware(RequestDelegate next)
    {
        _next = next;
    }

    public Task InvokeAsync(HttpContext context)
    {
        context.Response.OnStarting(() =>
        {
            var headers = context.Response.Headers;
            headers["X-Content-Type-Options"] = "nosniff";
            headers["Referrer-Policy"] = "no-referrer";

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
