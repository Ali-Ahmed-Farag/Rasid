using System.Text.Json;
using Rasid.Application.Common;
using Rasid.Application.Common.Exceptions;
using Rasid.Application.DTOs.Ai;
using Rasid.Application.Interfaces;
using Rasid.Application.Options;
using Rasid.Application.Services;
using Rasid.Domain.Enums;
using MsOptions = Microsoft.Extensions.Options.Options;

namespace Rasid.Application.Tests;

public sealed class ScanProcessorRetryTests
{
    private static readonly DateTime Now = new(2026, 12, 12, 12, 0, 0, DateTimeKind.Utc);

    private const string Worker = "worker-1";

    private sealed class FakeClock : IClock
    {
        public DateTime UtcNow => Now;
    }

    private sealed class FakeGateway : IAiGateway
    {
        public Func<Task<AiAnalysisResult>> Respond { get; set; } = () => Task.FromResult(ValidRaw());

        public List<(string Kind, TimeSpan Timeout, string Input)> Calls { get; } = new();

        public Task<AiAnalysisResult> AnalyzeTextAsync(string content, Guid requestId, TimeSpan timeout, CancellationToken cancellationToken = default)
        {
            Calls.Add(("text", timeout, content));
            return Respond();
        }

        public Task<AiAnalysisResult> AnalyzeLinkAsync(string url, Guid requestId, TimeSpan timeout, CancellationToken cancellationToken = default)
        {
            Calls.Add(("link", timeout, url));
            return Respond();
        }

        public Task<AiAnalysisResult> AnalyzeImageAsync(Stream image, string contentType, Guid requestId, TimeSpan timeout, CancellationToken cancellationToken = default)
        {
            Calls.Add(("image", timeout, contentType));
            return Respond();
        }

        public Task<AiHealthDto> GetHealthAsync(CancellationToken cancellationToken = default) =>
            throw new NotSupportedException();
    }

    private sealed class FakeCompletion : IScanCompletionService
    {
        public List<string> Completed { get; } = new();

        public List<string> Failed { get; } = new();

        public Task<bool> CompleteAsync(Guid scanId, string workerId, ValidatedAiResult result, CancellationToken cancellationToken = default)
        {
            Completed.Add(result.Verdict.ToString());
            return Task.FromResult(true);
        }

        public Task<bool> FailAsync(Guid scanId, string workerId, string errorCode, CancellationToken cancellationToken = default)
        {
            Failed.Add(errorCode);
            return Task.FromResult(true);
        }
    }

    private sealed class FakeClaimer : IScanJobClaimer
    {
        public List<(TimeSpan Delay, string Code)> Retries { get; } = new();

        public Task<ClaimedJob?> ClaimNextAsync(string workerId, ClaimFilter filter = ClaimFilter.Any, CancellationToken cancellationToken = default) =>
            throw new NotSupportedException();

        public Task<bool> HeartbeatAsync(Guid jobId, string workerId, CancellationToken cancellationToken = default) =>
            throw new NotSupportedException();

        public Task<bool> ScheduleRetryAsync(Guid jobId, string workerId, TimeSpan delay, string errorCode, CancellationToken cancellationToken = default)
        {
            Retries.Add((delay, errorCode));
            return Task.FromResult(true);
        }

        public Task<int> FailExpiredAsync(CancellationToken cancellationToken = default) =>
            throw new NotSupportedException();

        public Task<int> PurgeFinishedAsync(DateTime olderThanUtc, CancellationToken cancellationToken = default) =>
            throw new NotSupportedException();
    }

    private sealed class FakeFiles : ITempFileStore
    {
        public bool Missing { get; set; }

        public Stream OpenRead(string fileRef) => Missing
            ? throw new FileNotFoundException()
            : new MemoryStream(new byte[] { 0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A, 0, 0, 0, 13 });

        public Task<string> SaveAsync(Stream content, CancellationToken cancellationToken) => throw new NotSupportedException();

        public Task DeleteAsync(string fileRef, CancellationToken cancellationToken) => throw new NotSupportedException();

        public Task<IReadOnlyList<string>> ListOrphansAsync(DateTime olderThanUtc, CancellationToken cancellationToken) =>
            throw new NotSupportedException();
    }

    private static ClaimedJob ImageJob(int attempt = 1, int remainingSeconds = 85) =>
        new(Guid.NewGuid(), Guid.NewGuid(), InputType.Image, null, "file-ref", Now.AddSeconds(remainingSeconds), attempt);

    private static AiAnalysisResult ValidRaw(string factResearcher = "Succeeded") => new(
        "Safe",
        "Normal",
        0.9m,
        JsonSerializer.SerializeToElement("ملخص"),
        Array.Empty<JsonElement>(),
        new AiSourceDto?[] { new AiSourceDto("ModelAnalysis", "تحليل النظام", null) },
        new AiExtractedDto(Array.Empty<string?>(), Array.Empty<string?>(), Array.Empty<string?>(), Array.Empty<string?>()),
        new AiAgentsDto("Succeeded", "Succeeded", factResearcher, "Succeeded"),
        null);

    private static ClaimedJob Job(int attempt = 1, int remainingSeconds = 28, InputType type = InputType.Text, string? content = "hello") =>
        new(Guid.NewGuid(), Guid.NewGuid(), type, content, null, Now.AddSeconds(remainingSeconds), attempt);

    private static ScanProcessor Make(
        FakeGateway gateway,
        FakeCompletion completion,
        FakeClaimer claimer,
        IAiResultValidator? validator = null,
        FakeFiles? files = null) =>
        new(
            gateway,
            validator ?? new AiResultValidator(),
            completion,
            claimer,
            new FakeClock(),
            MsOptions.Create(new ScanOptions()),
            MsOptions.Create(new AiOptions()),
            files ?? new FakeFiles());

    private static Task<AiAnalysisResult> Throw(AiCallException ex) => Task.FromException<AiAnalysisResult>(ex);

    [Fact]
    public async Task Valid_response_completes_the_scan_without_failing_or_retrying()
    {
        var gateway = new FakeGateway();
        var completion = new FakeCompletion();
        var claimer = new FakeClaimer();

        await Make(gateway, completion, claimer).ProcessAsync(Job(), Worker);

        completion.Completed.Should().ContainSingle();
        completion.Failed.Should().BeEmpty();
        claimer.Retries.Should().BeEmpty();
        gateway.Calls.Should().ContainSingle().Which.Kind.Should().Be("text");
    }

    [Fact]
    public async Task Failed_agent_with_a_valid_response_still_completes()
    {
        var gateway = new FakeGateway { Respond = () => Task.FromResult(ValidRaw(factResearcher: "Failed")) };
        var completion = new FakeCompletion();

        await Make(gateway, completion, new FakeClaimer()).ProcessAsync(Job(), Worker);

        completion.Completed.Should().ContainSingle();
        completion.Failed.Should().BeEmpty();
    }

    [Fact]
    public async Task Link_scans_use_the_link_endpoint()
    {
        var gateway = new FakeGateway();

        await Make(gateway, new FakeCompletion(), new FakeClaimer())
            .ProcessAsync(Job(type: InputType.Link, content: "https://example.org"), Worker);

        gateway.Calls.Should().ContainSingle().Which.Should().Be(("link", gateway.Calls[0].Timeout, "https://example.org"));
    }

    [Fact]
    public async Task Retryable_failure_on_first_attempt_schedules_one_retry_with_backoff_and_does_not_fail()
    {
        var gateway = new FakeGateway { Respond = () => Throw(new AiCallException(ErrorCodes.AiUnavailable, true, "x")) };
        var completion = new FakeCompletion();
        var claimer = new FakeClaimer();

        await Make(gateway, completion, claimer).ProcessAsync(Job(attempt: 1), Worker);

        claimer.Retries.Should().ContainSingle().Which.Should().Be((TimeSpan.FromSeconds(2), ErrorCodes.AiUnavailable));
        completion.Failed.Should().BeEmpty();
        completion.Completed.Should().BeEmpty();
    }

    [Fact]
    public async Task Retryable_failure_on_the_last_attempt_fails_without_retry()
    {
        var gateway = new FakeGateway { Respond = () => Throw(new AiCallException(ErrorCodes.AiUnavailable, true, "x")) };
        var completion = new FakeCompletion();
        var claimer = new FakeClaimer();

        await Make(gateway, completion, claimer).ProcessAsync(Job(attempt: 2), Worker);

        completion.Failed.Should().Equal(ErrorCodes.AiUnavailable);
        claimer.Retries.Should().BeEmpty();
    }

    [Fact]
    public async Task Retryable_failure_with_less_than_ten_seconds_left_fails_without_retry()
    {
        var gateway = new FakeGateway { Respond = () => Throw(new AiCallException(ErrorCodes.AiUnavailable, true, "x")) };
        var completion = new FakeCompletion();
        var claimer = new FakeClaimer();

        await Make(gateway, completion, claimer).ProcessAsync(Job(attempt: 1, remainingSeconds: 9), Worker);

        completion.Failed.Should().Equal(ErrorCodes.AiUnavailable);
        claimer.Retries.Should().BeEmpty();
    }

    [Theory]
    [InlineData(ErrorCodes.AiTimeout)]
    [InlineData(ErrorCodes.PiiScrubFailed)]
    [InlineData(ErrorCodes.InternalError)]
    [InlineData(ErrorCodes.ImageUnsupported)]
    public async Task Non_retryable_failures_fail_with_the_same_code_and_never_retry(string code)
    {
        var gateway = new FakeGateway { Respond = () => Throw(new AiCallException(code, false, "x")) };
        var completion = new FakeCompletion();
        var claimer = new FakeClaimer();

        await Make(gateway, completion, claimer).ProcessAsync(Job(attempt: 1), Worker);

        completion.Failed.Should().Equal(code);
        claimer.Retries.Should().BeEmpty();
        gateway.Calls.Should().ContainSingle();
    }

    [Fact]
    public async Task Invalid_response_schema_fails_as_internal_error_without_retry()
    {
        var bad = ValidRaw() with { Verdict = "Safe", Category = null };
        var gateway = new FakeGateway { Respond = () => Task.FromResult(bad) };
        var completion = new FakeCompletion();
        var claimer = new FakeClaimer();

        await Make(gateway, completion, claimer).ProcessAsync(Job(), Worker);

        completion.Failed.Should().Equal(ErrorCodes.InternalError);
        completion.Completed.Should().BeEmpty();
        claimer.Retries.Should().BeEmpty();
    }

    [Fact]
    public async Task Unexpected_exception_from_the_gateway_fails_as_internal_error()
    {
        var gateway = new FakeGateway { Respond = () => Task.FromException<AiAnalysisResult>(new InvalidOperationException("boom")) };
        var completion = new FakeCompletion();

        await Make(gateway, completion, new FakeClaimer()).ProcessAsync(Job(), Worker);

        completion.Failed.Should().Equal(ErrorCodes.InternalError);
    }

    [Fact]
    public async Task Cancellation_propagates_and_writes_nothing()
    {
        var gateway = new FakeGateway { Respond = () => Task.FromException<AiAnalysisResult>(new OperationCanceledException()) };
        var completion = new FakeCompletion();
        var claimer = new FakeClaimer();

        var act = () => Make(gateway, completion, claimer).ProcessAsync(Job(), Worker);

        await act.Should().ThrowAsync<OperationCanceledException>();
        completion.Failed.Should().BeEmpty();
        completion.Completed.Should().BeEmpty();
        claimer.Retries.Should().BeEmpty();
    }

    [Theory]
    [InlineData(28, 25)]
    [InlineData(20, 18)]
    [InlineData(10, 8)]
    public async Task Call_timeout_is_the_smaller_of_the_ai_timeout_and_the_remaining_time_minus_two_seconds(int remaining, int expectedSeconds)
    {
        var gateway = new FakeGateway();

        await Make(gateway, new FakeCompletion(), new FakeClaimer()).ProcessAsync(Job(remainingSeconds: remaining), Worker);

        gateway.Calls.Should().ContainSingle().Which.Timeout.Should().Be(TimeSpan.FromSeconds(expectedSeconds));
    }

    [Theory]
    [InlineData(2)]
    [InlineData(1)]
    [InlineData(0)]
    [InlineData(-5)]
    public async Task No_time_left_fails_as_ai_timeout_without_calling_the_ai(int remaining)
    {
        var gateway = new FakeGateway();
        var completion = new FakeCompletion();

        await Make(gateway, completion, new FakeClaimer()).ProcessAsync(Job(remainingSeconds: remaining), Worker);

        completion.Failed.Should().Equal(ErrorCodes.AiTimeout);
        gateway.Calls.Should().BeEmpty();
    }

    [Fact]
    public async Task Image_job_sends_the_file_with_the_detected_content_type_and_80s_timeout()
    {
        var gateway = new FakeGateway();
        var completion = new FakeCompletion();

        await Make(gateway, completion, new FakeClaimer()).ProcessAsync(ImageJob(), Worker);

        gateway.Calls.Should().ContainSingle().Which.Should().Be(("image", TimeSpan.FromSeconds(80), "image/png"));
        completion.Completed.Should().ContainSingle();
    }

    [Fact]
    public async Task Missing_temp_file_fails_as_internal_error_without_retry()
    {
        var gateway = new FakeGateway();
        var completion = new FakeCompletion();
        var claimer = new FakeClaimer();

        await Make(gateway, completion, claimer, files: new FakeFiles { Missing = true }).ProcessAsync(ImageJob(), Worker);

        completion.Failed.Should().Equal(ErrorCodes.InternalError);
        claimer.Retries.Should().BeEmpty();
        gateway.Calls.Should().BeEmpty();
    }

    [Fact]
    public async Task Image_job_without_a_file_reference_fails_as_internal_error()
    {
        var completion = new FakeCompletion();

        await Make(new FakeGateway(), completion, new FakeClaimer())
            .ProcessAsync(Job(type: InputType.Image, content: null), Worker);

        completion.Failed.Should().Equal(ErrorCodes.InternalError);
    }

    [Theory]
    [InlineData(30, true)]
    [InlineData(29, false)]
    public async Task Image_retry_needs_thirty_seconds_left(int remaining, bool retried)
    {
        var gateway = new FakeGateway { Respond = () => Throw(new AiCallException(ErrorCodes.AiUnavailable, true, "x")) };
        var claimer = new FakeClaimer();

        await Make(gateway, new FakeCompletion(), claimer).ProcessAsync(ImageJob(remainingSeconds: remaining), Worker);

        claimer.Retries.Count.Should().Be(retried ? 1 : 0);
    }
}
