using System.Globalization;
using Rasid.Application.Localization;

namespace Rasid.Api.Middleware;

/// <summary>
/// بيرجّع Content-Language بلغة الرد الفعلية، وVary: Accept-Language عشان أي cache وسيط
/// ما يقدّمش رد بلغة غلط. لازم يشتغل بعد UseRequestLocalization.
/// </summary>
public sealed class ContentLanguageMiddleware
{
    private readonly RequestDelegate _next;

    public ContentLanguageMiddleware(RequestDelegate next)
    {
        _next = next;
    }

    public Task InvokeAsync(HttpContext context)
    {
        // بنقرا اللغة هنا (جوه سياق الـ request) مش جوه OnStarting.
        var language = CultureInfo.CurrentUICulture.TwoLetterISOLanguageName == Languages.English
            ? Languages.English
            : Languages.Arabic;

        context.Response.OnStarting(() =>
        {
            var headers = context.Response.Headers;
            headers["Content-Language"] = language;
            headers.Append("Vary", "Accept-Language");

            return Task.CompletedTask;
        });

        return _next(context);
    }
}