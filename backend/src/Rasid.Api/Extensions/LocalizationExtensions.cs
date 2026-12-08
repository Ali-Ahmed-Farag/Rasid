using System.Globalization;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Localization;
using Rasid.Api.Middleware;
using Rasid.Application.Localization;

namespace Rasid.Api.Extensions;

public static class LocalizationExtensions
{
    /// <summary>
    /// اللغة من هيدر Accept-Language بس (D1): ar وen فقط، en-* = en، وأي حاجة تانية أو هيدر غايب = ar.
    /// الـ UI culture هو اللي بيتغير، والـ CurrentCulture بيفضل Invariant (تنسيق ثابت).
    /// لازم تتحط قبل ExceptionHandlingMiddleware.
    /// </summary>
    public static IApplicationBuilder UseRasidLocalization(this IApplicationBuilder app)
    {
        // الكود اللي بيشتغل برا الـ request (BackgroundServices...) ياخد العربي مش لغة نظام الـ server.
        CultureInfo.DefaultThreadCurrentUICulture = new CultureInfo(Languages.Default);

        app.UseRequestLocalization(CreateOptions());
        app.UseMiddleware<ContentLanguageMiddleware>();

        return app;
    }

    public static RequestLocalizationOptions CreateOptions()
    {
        var options = new RequestLocalizationOptions
        {
            DefaultRequestCulture = new RequestCulture(CultureInfo.InvariantCulture, new CultureInfo(Languages.Default)),
            SupportedCultures = new List<CultureInfo> { CultureInfo.InvariantCulture },
            SupportedUICultures = Languages.Supported.Select(language => new CultureInfo(language)).ToList(),
            FallBackToParentUICultures = true,

            // Content-Language بيتكتب من ContentLanguageMiddleware (الـ Culture هنا Invariant).
            ApplyCurrentCultureToResponseHeaders = false,
        };

        // الهيدر بس: مفيش ?culture= ولا cookie.
        options.RequestCultureProviders.Clear();
        options.RequestCultureProviders.Add(new AcceptLanguageHeaderRequestCultureProvider());

        return options;
    }
}