using System.Net.Http.Headers;
using System.Text.Json;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Hosting;
using Microsoft.AspNetCore.TestHost;
using Microsoft.Extensions.Hosting;
using Rasid.Api.Middleware;
using Rasid.Application.Common;
using Rasid.Application.Common.Exceptions;

namespace Rasid.Api.IntegrationTests;

public class ExceptionHandlingMiddlewareTests
{
    private static readonly Dictionary<string, (Func<Exception> Create, int Status, string Code)> Cases = new()
    {
        ["validation_error"] = (() => new ValidationFailedException("content", "مطلوب"), 400, ErrorCodes.ValidationError),
        ["unauthorized"] = (() => new UnauthorizedException(), 401, ErrorCodes.Unauthorized),
        ["forbidden"] = (() => new ForbiddenException(), 403, ErrorCodes.Forbidden),
        ["not_found"] = (() => new NotFoundException(), 404, ErrorCodes.NotFound),
        ["model_quality_unavailable"] = (
            () => new NotFoundException("مفيش تقرير جودة منشور لسه.", ErrorCodes.ModelQualityUnavailable),
            404,
            ErrorCodes.ModelQualityUnavailable),
        ["conflict"] = (() => new ConflictException(), 409, ErrorCodes.Conflict),
        ["file_too_large"] = (() => new AppException(ErrorCodes.FileTooLarge, "كبيرة"), 413, ErrorCodes.FileTooLarge),
        ["unsupported_media_type"] = (
            () => new AppException(ErrorCodes.UnsupportedMediaType, "نوع غلط"),
            415,
            ErrorCodes.UnsupportedMediaType),
        ["image_unsupported"] = (
            () => new AppException(ErrorCodes.ImageUnsupported, "الصورة مش مدعومة"),
            422,
            ErrorCodes.ImageUnsupported),
        ["pii_scrub_failed"] = (() => new ScrubFailedException(), 422, ErrorCodes.PiiScrubFailed),
        ["rate_limited"] = (() => new RateLimitedException(30), 429, ErrorCodes.RateLimited),
        ["internal_error"] = (
            () => new AppException(ErrorCodes.InternalError, "internal detail"),
            500,
            ErrorCodes.InternalError),
        ["ai_unavailable"] = (
            () => new AiCallException(ErrorCodes.AiUnavailable, true, "provider down"),
            503,
            ErrorCodes.AiUnavailable),
        ["ai_timeout"] = (
            () => new AiCallException(ErrorCodes.AiTimeout, false, "too slow"),
            504,
            ErrorCodes.AiTimeout),
    };

    public static TheoryData<string> CaseNames()
    {
        var data = new TheoryData<string>();
        foreach (var key in Cases.Keys)
        {
            data.Add(key);
        }

        return data;
    }

    private static async Task<(HttpResponseMessage Response, string Body)> SendAsync(Exception toThrow)
    {
        using var host = await new HostBuilder()
            .ConfigureWebHost(web => web
                .UseTestServer()
                .Configure(app =>
                {
                    app.UseMiddleware<ExceptionHandlingMiddleware>();
                    app.Run(_ => throw toThrow);
                }))
            .StartAsync();

        var response = await host.GetTestClient().GetAsync("/");
        var body = await response.Content.ReadAsStringAsync();
        return (response, body);
    }

    [Theory]
    [MemberData(nameof(CaseNames))]
    public async Task Each_exception_maps_to_the_right_status_and_code(string caseName)
    {
        var (create, expectedStatus, expectedCode) = Cases[caseName];

        var (response, body) = await SendAsync(create());

        ((int)response.StatusCode).Should().Be(expectedStatus, "case {0}", caseName);
        using var json = JsonDocument.Parse(body);
        json.RootElement.GetProperty("code").GetString().Should().Be(expectedCode, "case {0}", caseName);
        json.RootElement.GetProperty("message").GetString().Should().NotBeNullOrWhiteSpace();
    }

    [Theory]
    [MemberData(nameof(CaseNames))]
    public async Task Every_error_body_has_a_trace_id_and_json_content_type(string caseName)
    {
        var (response, body) = await SendAsync(Cases[caseName].Create());

        response.Content.Headers.ContentType?.MediaType.Should().Be("application/json");
        using var json = JsonDocument.Parse(body);
        json.RootElement.GetProperty("traceId").GetString().Should().NotBeNullOrWhiteSpace();
    }

    [Fact]
    public async Task Validation_error_includes_details()
    {
        var (_, body) = await SendAsync(new ValidationFailedException("content", "مطلوب"));

        using var json = JsonDocument.Parse(body);
        var details = json.RootElement.GetProperty("details");
        details.GetArrayLength().Should().Be(1);
        details[0].GetProperty("field").GetString().Should().Be("content");
        details[0].GetProperty("message").GetString().Should().Be("مطلوب");
    }

    [Theory]
    [MemberData(nameof(CaseNames))]
    public async Task Only_validation_error_has_details(string caseName)
    {
        if (caseName == "validation_error")
        {
            return;
        }

        var (_, body) = await SendAsync(Cases[caseName].Create());

        using var json = JsonDocument.Parse(body);
        json.RootElement.TryGetProperty("details", out _).Should().BeFalse("case {0}", caseName);
    }

    [Fact]
    public async Task Unhandled_exception_returns_500_without_leaking_details()
    {
        var (response, body) = await SendAsync(
            new InvalidOperationException("secret connection string Password=hunter2"));

        ((int)response.StatusCode).Should().Be(500);
        using var json = JsonDocument.Parse(body);
        json.RootElement.GetProperty("code").GetString().Should().Be(ErrorCodes.InternalError);
        body.Should().NotContain("hunter2");
        body.Should().NotContain("secret");
        body.Should().NotContain("InvalidOperationException");
        body.Should().NotContain(" at ");
        body.Should().NotContain("StackTrace");
    }

    [Fact]
    public async Task Internal_app_exception_message_is_not_exposed_on_5xx()
    {
        var (_, body) = await SendAsync(new AppException(ErrorCodes.InternalError, "internal detail"));

        body.Should().NotContain("internal detail");
    }

    [Fact]
    public async Task Rate_limited_sets_retry_after_header()
    {
        var (response, _) = await SendAsync(new RateLimitedException(30));

        response.Headers.TryGetValues("Retry-After", out var values).Should().BeTrue();
        values!.Single().Should().Be("30");
    }

    [Fact]
    public void Every_error_code_has_an_http_status()
    {
        foreach (var code in ErrorCodes.All)
        {
            ErrorHttpMapping.Statuses.Should().ContainKey(code);
        }
    }

    [Fact]
    public void Status_mapping_has_no_codes_outside_ErrorCodes()
    {
        ErrorHttpMapping.Statuses.Keys.Should().BeSubsetOf(ErrorCodes.All);
    }
}
