using System.Globalization;
using System.Text.Json;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Hosting;
using Microsoft.AspNetCore.TestHost;
using Microsoft.Extensions.Hosting;
using Rasid.Api.Extensions;
using Rasid.Api.Middleware;
using Rasid.Application.Common;
using Rasid.Application.Common.Exceptions;
using Rasid.Application.Localization;

namespace Rasid.Api.IntegrationTests;

/// <summary>اللغة من Accept-Language (D1): pipeline صغير (localization + exception handler) من غير DB.</summary>
public class LocalizationMiddlewareTests
{
    // الـ exception بيتعمل جوه الـ request (factory) عشان رسالته تاخد لغة الـ request مش لغة thread الاختبار.
    private static async Task<(HttpResponseMessage Response, JsonDocument Json)> SendAsync(
        Func<Exception> factory,
        string? acceptLanguage = null,
        string path = "/",
        string? cookie = null)
    {
        using var host = await new HostBuilder()
            .ConfigureWebHost(web => web
                .UseTestServer()
                .Configure(app =>
                {
                    app.UseRasidLocalization();
                    app.UseMiddleware<ExceptionHandlingMiddleware>();
                    app.Run(_ => throw factory());
                }))
            .StartAsync();

        var request = new HttpRequestMessage(HttpMethod.Get, path);

        if (acceptLanguage is not null)
        {
            request.Headers.TryAddWithoutValidation("Accept-Language", acceptLanguage);
        }

        if (cookie is not null)
        {
            request.Headers.TryAddWithoutValidation("Cookie", cookie);
        }

        var response = await host.GetTestClient().SendAsync(request);
        var json = JsonDocument.Parse(await response.Content.ReadAsStringAsync());

        return (response, json);
    }

    [Theory]
    [InlineData(null, "ar")]
    [InlineData("ar", "ar")]
    [InlineData("ar-EG", "ar")]
    [InlineData("en", "en")]
    [InlineData("en-US", "en")]
    [InlineData("en-GB,en;q=0.9", "en")]
    [InlineData("fr", "ar")]
    [InlineData("de-DE,de;q=0.9", "ar")]
    [InlineData("fr-FR,fr;q=0.9,en;q=0.8", "en")]
    [InlineData("*", "ar")]
    [InlineData("!!!", "ar")]
    public async Task Language_comes_from_Accept_Language_and_defaults_to_arabic(string? header, string expected)
    {
        var (response, json) = await SendAsync(() => new ForbiddenException(), header);
        using var _ = json;

        ((int)response.StatusCode).Should().Be(403);
        json.RootElement.GetProperty("code").GetString().Should().Be(ErrorCodes.Forbidden);
        json.RootElement.GetProperty("message").GetString()
            .Should().Be(Messages.Get(ErrorCodes.Forbidden, new CultureInfo(expected)));

        response.Content.Headers.ContentLanguage.Should().ContainSingle().Which.Should().Be(expected);
        response.Headers.Vary.Should().Contain("Accept-Language");
    }

    [Fact]
    public async Task Query_string_and_cookie_do_not_change_the_language()
    {
        var (response, json) = await SendAsync(
            () => new ForbiddenException(),
            acceptLanguage: null,
            path: "/?culture=en&ui-culture=en",
            cookie: ".AspNetCore.Culture=c%3Den%7Cuic%3Den");
        using var _ = json;

        json.RootElement.GetProperty("message").GetString()
            .Should().Be(Messages.Get(ErrorCodes.Forbidden, new CultureInfo("ar")));
        response.Content.Headers.ContentLanguage.Should().ContainSingle().Which.Should().Be("ar");
    }

    [Fact]
    public async Task Code_details_and_trace_id_are_identical_across_languages_and_only_the_message_changes()
    {
        var (_, arabic) = await SendAsync(() => new ValidationFailedException("content", "x"), "ar");
        var (_, english) = await SendAsync(() => new ValidationFailedException("content", "x"), "en");
        using var arabicJson = arabic;
        using var englishJson = english;

        englishJson.RootElement.GetProperty("code").GetString()
            .Should().Be(arabicJson.RootElement.GetProperty("code").GetString())
            .And.Be(ErrorCodes.ValidationError);

        englishJson.RootElement.GetProperty("details")[0].GetProperty("field").GetString().Should().Be("content");
        arabicJson.RootElement.GetProperty("details")[0].GetProperty("field").GetString().Should().Be("content");

        englishJson.RootElement.GetProperty("message").GetString().Should().Be("The input is invalid.");
        arabicJson.RootElement.GetProperty("message").GetString().Should().Be("المدخلات غير صالحة.");

        englishJson.RootElement.GetProperty("traceId").GetString().Should().NotBeNullOrWhiteSpace();
    }

    [Theory]
    [InlineData("ar")]
    [InlineData("en")]
    public async Task Unhandled_errors_use_the_localized_generic_message_without_leaking(string language)
    {
        var (response, json) = await SendAsync(
            () => new InvalidOperationException("secret connection string Password=hunter2"),
            language);
        using var _ = json;

        ((int)response.StatusCode).Should().Be(500);
        json.RootElement.GetProperty("code").GetString().Should().Be(ErrorCodes.InternalError);
        json.RootElement.GetProperty("message").GetString()
            .Should().Be(Messages.Get(ErrorCodes.InternalError, new CultureInfo(language)));
        json.RootElement.GetRawText().Should().NotContain("hunter2");
    }

    [Fact]
    public async Task Internal_app_exception_message_is_replaced_by_the_localized_generic_message()
    {
        var (_, json) = await SendAsync(() => new AppException(ErrorCodes.InternalError, "internal detail"), "en");
        using var _ = json;

        json.RootElement.GetProperty("message").GetString().Should().Be("Something went wrong on our side. Please try again.");
        json.RootElement.GetRawText().Should().NotContain("internal detail");
    }

    [Fact]
    public async Task Rate_limited_message_is_localized_and_retry_after_is_kept()
    {
        var (response, json) = await SendAsync(() => new RateLimitedException(30), "en");
        using var _ = json;

        ((int)response.StatusCode).Should().Be(429);
        response.Headers.GetValues("Retry-After").Single().Should().Be("30");
        json.RootElement.GetProperty("message").GetString().Should().Be("Too many requests. Please try again shortly.");
    }
}