using System.Net;
using System.Text;
using System.Text.Json;
using Microsoft.Extensions.Logging.Abstractions;
using Rasid.Application.Common;
using Rasid.Application.Common.Exceptions;
using Rasid.Application.Options;
using Rasid.Infrastructure.Ai;
using MsOptions = Microsoft.Extensions.Options.Options;

namespace Rasid.Infrastructure.Tests;

public sealed class AiGatewayTests
{
    private const string Key = "test-service-key-123";

    private const string ValidBody = """
        {
          "verdict": "Dangerous", "category": "Scam", "confidence": 0.93,
          "summary": "ملخص", "reasons": ["سبب"],
          "sources": [ { "type": "ModelAnalysis", "title": "تحليل النظام", "url": null } ],
          "extracted": { "claims": [], "links": [], "phones": [], "entities": [] },
          "agents": { "messageAnalyzer": "Succeeded", "linkChecker": "Succeeded", "factResearcher": "Succeeded", "verdictWriter": "Succeeded" },
          "ocrText": null
        }
        """;

    private sealed record Captured(HttpMethod Method, string Path, IReadOnlyDictionary<string, string> Headers, string? Body);

    private sealed class StubHandler : HttpMessageHandler
    {
        private readonly Func<HttpRequestMessage, CancellationToken, Task<HttpResponseMessage>> _respond;

        public StubHandler(Func<HttpRequestMessage, CancellationToken, Task<HttpResponseMessage>> respond)
        {
            _respond = respond;
        }

        public List<Captured> Requests { get; } = new();

        protected override async Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, CancellationToken cancellationToken)
        {
            var headers = request.Headers.ToDictionary(h => h.Key, h => string.Join(",", h.Value), StringComparer.OrdinalIgnoreCase);
            var body = request.Content is null ? null : await request.Content.ReadAsStringAsync(cancellationToken);

            Requests.Add(new Captured(request.Method, request.RequestUri!.AbsolutePath, headers, body));

            return await _respond(request, cancellationToken);
        }
    }

    private static HttpResponseMessage Json(HttpStatusCode status, string body) =>
        new(status) { Content = new StringContent(body, Encoding.UTF8, "application/json") };

    private static StubHandler Returning(HttpStatusCode status, string body = ValidBody) =>
        new((_, _) => Task.FromResult(Json(status, body)));

    private static AiGateway CreateGateway(StubHandler handler, string key = Key) =>
        new(
            new HttpClient(handler) { BaseAddress = new Uri("http://rasid-ai:8000/"), Timeout = Timeout.InfiniteTimeSpan },
            MsOptions.Create(new AiOptions { ServiceKey = key }),
            NullLogger<AiGateway>.Instance);

    private static readonly TimeSpan Timeout25 = TimeSpan.FromSeconds(25);

    [Fact]
    public async Task Text_success_returns_parsed_result_and_sends_the_right_request()
    {
        var handler = Returning(HttpStatusCode.OK);
        var requestId = Guid.NewGuid();

        var result = await CreateGateway(handler).AnalyzeTextAsync("hello", requestId, Timeout25);

        result.Verdict.Should().Be("Dangerous");
        result.Confidence.Should().Be(0.93m);

        var request = handler.Requests.Should().ContainSingle().Which;
        request.Method.Should().Be(HttpMethod.Post);
        request.Path.Should().Be("/v1/analyze/text");
        request.Headers["X-Service-Key"].Should().Be(Key);
        request.Headers["X-Request-Id"].Should().Be(requestId.ToString());
    }

    [Fact]
    public async Task Text_request_body_has_only_the_content_field()
    {
        var handler = Returning(HttpStatusCode.OK);

        await CreateGateway(handler).AnalyzeTextAsync("hello", Guid.NewGuid(), Timeout25);

        using var doc = JsonDocument.Parse(handler.Requests[0].Body!);
        doc.RootElement.EnumerateObject().Select(p => p.Name).Should().Equal("content");
        doc.RootElement.GetProperty("content").GetString().Should().Be("hello");
    }

    [Fact]
    public async Task Link_request_goes_to_link_endpoint_with_only_the_url_field()
    {
        var handler = Returning(HttpStatusCode.OK);

        await CreateGateway(handler).AnalyzeLinkAsync("https://example.org/x", Guid.NewGuid(), Timeout25);

        handler.Requests[0].Path.Should().Be("/v1/analyze/link");

        using var doc = JsonDocument.Parse(handler.Requests[0].Body!);
        doc.RootElement.EnumerateObject().Select(p => p.Name).Should().Equal("url");
    }

    [Fact]
    public async Task Each_call_sends_the_request_id_it_was_given()
    {
        var handler = Returning(HttpStatusCode.OK);
        var gateway = CreateGateway(handler);
        var first = Guid.NewGuid();
        var second = Guid.NewGuid();

        await gateway.AnalyzeTextAsync("a", first, Timeout25);
        await gateway.AnalyzeTextAsync("a", second, Timeout25);

        handler.Requests.Select(r => r.Headers["X-Request-Id"]).Should().Equal(first.ToString(), second.ToString());
    }

    [Theory]
    [InlineData(400, ErrorCodes.InternalError, false)]
    [InlineData(401, ErrorCodes.InternalError, false)]
    [InlineData(413, ErrorCodes.FileTooLarge, false)]
    [InlineData(415, ErrorCodes.UnsupportedMediaType, false)]
    [InlineData(429, ErrorCodes.AiUnavailable, true)]
    [InlineData(500, ErrorCodes.InternalError, false)]
    [InlineData(502, ErrorCodes.InternalError, false)]
    [InlineData(503, ErrorCodes.AiUnavailable, true)]
    [InlineData(504, ErrorCodes.AiTimeout, false)]
    public async Task Status_codes_map_to_code_and_retryable(int status, string code, bool retryable)
    {
        var handler = Returning((HttpStatusCode)status, """{ "code": "whatever", "message": "x" }""");

        var act = () => CreateGateway(handler).AnalyzeTextAsync("hello", Guid.NewGuid(), Timeout25);

        var exception = (await act.Should().ThrowAsync<AiCallException>()).Which;
        exception.Code.Should().Be(code);
        exception.Retryable.Should().Be(retryable);
    }

    [Theory]
    [InlineData("""{ "code": "pii_scrub_failed", "message": "x" }""", ErrorCodes.PiiScrubFailed)]
    [InlineData("""{ "code": "image_unsupported", "message": "x" }""", ErrorCodes.ImageUnsupported)]
    [InlineData("""{ "code": "validation_error", "message": "x" }""", ErrorCodes.InternalError)]
    [InlineData("not json", ErrorCodes.InternalError)]
    [InlineData("", ErrorCodes.InternalError)]
    public async Task Status_422_maps_by_error_body_code_and_is_never_retried(string body, string code)
    {
        var handler = Returning((HttpStatusCode)422, body);

        var act = () => CreateGateway(handler).AnalyzeTextAsync("hello", Guid.NewGuid(), Timeout25);

        var exception = (await act.Should().ThrowAsync<AiCallException>()).Which;
        exception.Code.Should().Be(code);
        exception.Retryable.Should().BeFalse();
    }

    [Fact]
    public async Task Connection_error_is_retryable_ai_unavailable()
    {
        var handler = new StubHandler((_, _) => throw new HttpRequestException("connection refused"));

        var act = () => CreateGateway(handler).AnalyzeTextAsync("hello", Guid.NewGuid(), Timeout25);

        var exception = (await act.Should().ThrowAsync<AiCallException>()).Which;
        exception.Code.Should().Be(ErrorCodes.AiUnavailable);
        exception.Retryable.Should().BeTrue();
    }

    [Fact]
    public async Task Call_timeout_is_ai_timeout_and_not_retryable()
    {
        var handler = new StubHandler(async (_, ct) =>
        {
            await Task.Delay(Timeout.Infinite, ct);
            return new HttpResponseMessage(HttpStatusCode.OK);
        });

        var act = () => CreateGateway(handler).AnalyzeTextAsync("hello", Guid.NewGuid(), TimeSpan.FromMilliseconds(100));

        var exception = (await act.Should().ThrowAsync<AiCallException>()).Which;
        exception.Code.Should().Be(ErrorCodes.AiTimeout);
        exception.Retryable.Should().BeFalse();
    }

    [Fact]
    public async Task No_time_left_fails_as_timeout_without_calling_the_ai()
    {
        var handler = Returning(HttpStatusCode.OK);

        var act = () => CreateGateway(handler).AnalyzeTextAsync("hello", Guid.NewGuid(), TimeSpan.Zero);

        (await act.Should().ThrowAsync<AiCallException>()).Which.Code.Should().Be(ErrorCodes.AiTimeout);
        handler.Requests.Should().BeEmpty();
    }

    [Fact]
    public async Task Caller_cancellation_is_not_converted_to_a_timeout()
    {
        var handler = Returning(HttpStatusCode.OK);
        using var cts = new CancellationTokenSource();
        await cts.CancelAsync();

        var act = () => CreateGateway(handler).AnalyzeTextAsync("hello", Guid.NewGuid(), Timeout25, cts.Token);

        await act.Should().ThrowAsync<OperationCanceledException>();
    }

    [Theory]
    [InlineData("not json")]
    [InlineData("null")]
    [InlineData("")]
    public async Task Malformed_success_body_is_internal_error_not_retryable(string body)
    {
        var handler = Returning(HttpStatusCode.OK, body);

        var act = () => CreateGateway(handler).AnalyzeTextAsync("hello", Guid.NewGuid(), Timeout25);

        var exception = (await act.Should().ThrowAsync<AiCallException>()).Which;
        exception.Code.Should().Be(ErrorCodes.InternalError);
        exception.Retryable.Should().BeFalse();
    }

    [Theory]
    [InlineData("")]
    [InlineData("   ")]
    public async Task Missing_service_key_fails_without_calling_the_ai(string key)
    {
        var handler = Returning(HttpStatusCode.OK);

        var act = () => CreateGateway(handler, key).AnalyzeTextAsync("hello", Guid.NewGuid(), Timeout25);

        (await act.Should().ThrowAsync<AiCallException>()).Which.Code.Should().Be(ErrorCodes.InternalError);
        handler.Requests.Should().BeEmpty();
    }

    [Fact]
    public async Task Error_messages_never_leak_content_response_body_or_the_service_key()
    {
        var handler = Returning(HttpStatusCode.InternalServerError, "SECRET-RESPONSE-BODY");

        var act = () => CreateGateway(handler).AnalyzeTextAsync("SECRET-USER-CONTENT", Guid.NewGuid(), Timeout25);

        var exception = (await act.Should().ThrowAsync<AiCallException>()).Which;
        exception.ToString().Should().NotContain("SECRET-USER-CONTENT");
        exception.ToString().Should().NotContain("SECRET-RESPONSE-BODY");
        exception.ToString().Should().NotContain(Key);
    }

    [Fact]
    public async Task Health_success_returns_dto_and_sends_the_service_key()
    {
        var handler = Returning(HttpStatusCode.OK, """{ "status": "ok", "activeModel": "bge-m3" }""");

        var health = await CreateGateway(handler).GetHealthAsync();

        health.Status.Should().Be("ok");
        health.ActiveModel.Should().Be("bge-m3");

        var request = handler.Requests.Should().ContainSingle().Which;
        request.Method.Should().Be(HttpMethod.Get);
        request.Path.Should().Be("/v1/health");
        request.Headers["X-Service-Key"].Should().Be(Key);
    }

    [Fact]
    public async Task Health_failure_is_ai_unavailable()
    {
        var handler = Returning(HttpStatusCode.ServiceUnavailable, "{}");

        var act = () => CreateGateway(handler).GetHealthAsync();

        (await act.Should().ThrowAsync<AiCallException>()).Which.Code.Should().Be(ErrorCodes.AiUnavailable);
    }
}