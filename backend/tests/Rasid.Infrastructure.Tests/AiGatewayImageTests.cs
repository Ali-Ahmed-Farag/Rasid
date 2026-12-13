using System.Text;
using System.Text.RegularExpressions;
using Microsoft.Extensions.Logging.Abstractions;
using Rasid.Application.Common;
using Rasid.Application.Common.Exceptions;
using Rasid.Application.Options;
using Rasid.Application.Services;
using Rasid.Domain.Enums;
using Rasid.Infrastructure.Ai;
using WireMock.RequestBuilders;
using WireMock.ResponseBuilders;
using WireMock.Server;
using MsOptions = Microsoft.Extensions.Options.Options;

namespace Rasid.Infrastructure.Tests;

public sealed class AiGatewayImageTests : IDisposable
{
    private const string Key = "test-service-key-123";

    private const string EmptyOcrBody = """
        {
          "verdict": "Unsure", "category": null, "confidence": 0,
          "summary": "مفيش نص واضح في الصورة.", "reasons": [], "sources": [],
          "extracted": { "claims": [], "links": [], "phones": [], "entities": [] },
          "agents": { "messageAnalyzer": "Skipped", "linkChecker": "Skipped", "factResearcher": "Skipped", "verdictWriter": "Skipped" },
          "ocrText": ""
        }
        """;

    private static readonly TimeSpan Timeout25 = TimeSpan.FromSeconds(25);

    private readonly WireMockServer _server = WireMockServer.Start();
    private readonly HttpClient _http;

    public AiGatewayImageTests()
    {
        _http = new HttpClient { BaseAddress = new Uri(_server.Url! + "/"), Timeout = Timeout.InfiniteTimeSpan };
    }

    public void Dispose()
    {
        _http.Dispose();
        _server.Stop();
        _server.Dispose();
    }

    private AiGateway CreateGateway() =>
        new(_http, MsOptions.Create(new AiOptions { ServiceKey = Key }), NullLogger<AiGateway>.Instance);

    private static MemoryStream Image() => new(Encoding.ASCII.GetBytes("fake-image-bytes"));

    private void Respond(int status, string body, TimeSpan? delay = null)
    {
        var response = Response.Create()
            .WithStatusCode(status)
            .WithHeader("Content-Type", "application/json")
            .WithBody(body);

        if (delay is { } wait)
        {
            response = response.WithDelay(wait);
        }

        _server.Given(Request.Create().WithPath("/v1/analyze/image").UsingPost()).RespondWith(response);
    }

    private async Task<AiCallException> FailsAsync(TimeSpan timeout)
    {
        var act = () => CreateGateway().AnalyzeImageAsync(Image(), "image/png", Guid.NewGuid(), timeout);

        return (await act.Should().ThrowAsync<AiCallException>()).Which;
    }

    [Theory]
    [InlineData("image/jpeg", "image.jpg")]
    [InlineData("image/png", "image.png")]
    [InlineData("image/webp", "image.webp")]
    public async Task Sends_a_single_file_part_with_the_right_headers(string contentType, string fileName)
    {
        Respond(200, EmptyOcrBody);
        var requestId = Guid.NewGuid();

        await CreateGateway().AnalyzeImageAsync(Image(), contentType, requestId, Timeout25);

        var request = _server.LogEntries.Should().ContainSingle().Which.RequestMessage!;
        var body = request.Body ?? Encoding.UTF8.GetString(request.BodyAsBytes!);

        string.Join(",", request.Headers!["X-Service-Key"]).Should().Be(Key);
        string.Join(",", request.Headers!.Single(h => h.Key.Equals("X-Request-Id", StringComparison.OrdinalIgnoreCase)).Value).Should().Be(requestId.ToString());
        string.Join(",", request.Headers!["Content-Type"]).Should().StartWith("multipart/form-data");

        Regex.Matches(body, "Content-Disposition", RegexOptions.IgnoreCase).Count.Should().Be(1);
        body.Should().Contain("name=\"file\"");
        body.Should().Contain($"filename=\"{fileName}\"");
        body.Should().Contain(contentType);
        body.Should().Contain("fake-image-bytes");
        body.Should().NotContainEquivalentOf("scanId");
        body.Should().NotContainEquivalentOf("userId");
        request.Headers!.Keys.Should().NotContain(key =>
            key.Contains("scan", StringComparison.OrdinalIgnoreCase) || key.Contains("user-id", StringComparison.OrdinalIgnoreCase));
    }

    [Fact]
    public async Task Empty_ocr_response_is_parsed_and_accepted_for_an_image()
    {
        Respond(200, EmptyOcrBody);

        var raw = await CreateGateway().AnalyzeImageAsync(Image(), "image/png", Guid.NewGuid(), Timeout25);
        var result = new AiResultValidator().Validate(raw, InputType.Image);

        result.Verdict.Should().Be(Verdict.Unsure);
        result.Category.Should().BeNull();
        result.OcrText.Should().BeEmpty();
    }

    [Theory]
    [InlineData(400, ErrorCodes.InternalError, false)]
    [InlineData(401, ErrorCodes.InternalError, false)]
    [InlineData(413, ErrorCodes.FileTooLarge, false)]
    [InlineData(415, ErrorCodes.UnsupportedMediaType, false)]
    [InlineData(429, ErrorCodes.AiUnavailable, true)]
    [InlineData(500, ErrorCodes.InternalError, false)]
    [InlineData(503, ErrorCodes.AiUnavailable, true)]
    [InlineData(504, ErrorCodes.AiTimeout, false)]
    public async Task Status_codes_map_to_code_and_retryable(int status, string code, bool retryable)
    {
        Respond(status, """{ "code": "whatever", "message": "x" }""");

        var exception = await FailsAsync(Timeout25);

        exception.Code.Should().Be(code);
        exception.Retryable.Should().Be(retryable);
    }

    [Theory]
    [InlineData("""{ "code": "pii_scrub_failed", "message": "x" }""", ErrorCodes.PiiScrubFailed)]
    [InlineData("""{ "code": "image_unsupported", "message": "x" }""", ErrorCodes.ImageUnsupported)]
    [InlineData("not json", ErrorCodes.InternalError)]
    public async Task Status_422_maps_by_error_body_code(string body, string code)
    {
        Respond(422, body);

        var exception = await FailsAsync(Timeout25);

        exception.Code.Should().Be(code);
        exception.Retryable.Should().BeFalse();
    }

    [Fact]
    public async Task Slow_response_is_ai_timeout_and_not_retryable()
    {
        Respond(200, EmptyOcrBody, TimeSpan.FromSeconds(5));

        var exception = await FailsAsync(TimeSpan.FromMilliseconds(200));

        exception.Code.Should().Be(ErrorCodes.AiTimeout);
        exception.Retryable.Should().BeFalse();
    }

    [Fact]
    public async Task Connection_error_is_retryable_ai_unavailable()
    {
        _server.Stop();

        var exception = await FailsAsync(Timeout25);

        exception.Code.Should().Be(ErrorCodes.AiUnavailable);
        exception.Retryable.Should().BeTrue();
    }

    [Fact]
    public async Task Unknown_content_type_fails_without_calling_the_ai()
    {
        var act = () => CreateGateway().AnalyzeImageAsync(Image(), "image/gif", Guid.NewGuid(), Timeout25);

        (await act.Should().ThrowAsync<AiCallException>()).Which.Code.Should().Be(ErrorCodes.InternalError);
        _server.LogEntries.Should().BeEmpty();
    }
}
