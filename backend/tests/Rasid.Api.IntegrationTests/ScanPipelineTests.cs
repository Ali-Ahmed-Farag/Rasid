using Rasid.Api.IntegrationTests.Fixtures;
using Rasid.Api.IntegrationTests.TestSupport;
using Rasid.Application.Common;
using Rasid.Application.Common.Exceptions;
using static Rasid.Api.IntegrationTests.TestSupport.PipelineHarness;

namespace Rasid.Api.IntegrationTests;

/// <summary>المسار الكامل: POST ← الـ Worker ← الـ AI المزيّف ← الحالة النهائية. الـ Workers شغالة هنا بس.</summary>
public sealed class ScanPipelineTests : IClassFixture<SqlServerFixture>
{
    private static readonly TimeSpan Wait = TimeSpan.FromSeconds(25);

    private readonly SqlServerFixture _fixture;

    public ScanPipelineTests(SqlServerFixture fixture)
    {
        _fixture = fixture;
    }

    [Fact]
    public async Task Text_scan_goes_from_pending_to_completed_through_the_worker()
    {
        var cs = await _fixture.CreateMigratedDatabaseAsync();
        var gateway = new ScriptedAiGateway((_, _, _) => Task.FromResult(ValidRaw()));

        await using var host = CreateHost(cs, gateway);
        using var client = await AuthenticatedClientAsync(host.Factory);

        var id = await CreateTextScanAsync(client);
        var result = await WaitForFinalAsync(client, id, Wait);

        result.GetProperty("status").GetString().Should().Be("Completed");
        result.GetProperty("verdict").GetString().Should().Be("Safe");
        result.GetProperty("agents").GetProperty("messageAnalyzer").GetString().Should().Be("Succeeded");
        gateway.Calls.Should().Be(1);
    }

    [Fact]
    public async Task Transient_failure_is_retried_once_and_then_completes()
    {
        var cs = await _fixture.CreateMigratedDatabaseAsync();
        var gateway = new ScriptedAiGateway((call, _, _) => call == 1
            ? Task.FromException<Rasid.Application.DTOs.Ai.AiAnalysisResult>(new AiCallException(ErrorCodes.AiUnavailable, true, "x"))
            : Task.FromResult(ValidRaw()));

        await using var host = CreateHost(cs, gateway);
        using var client = await AuthenticatedClientAsync(host.Factory);

        var id = await CreateTextScanAsync(client);
        var result = await WaitForFinalAsync(client, id, Wait);

        result.GetProperty("status").GetString().Should().Be("Completed");
        gateway.Calls.Should().Be(2);
    }

    [Fact]
    public async Task Ai_timeout_fails_the_scan_with_a_stable_code_and_is_not_retried()
    {
        var cs = await _fixture.CreateMigratedDatabaseAsync();
        var gateway = new ScriptedAiGateway((_, _, _) =>
            Task.FromException<Rasid.Application.DTOs.Ai.AiAnalysisResult>(new AiCallException(ErrorCodes.AiTimeout, false, "x")));

        await using var host = CreateHost(cs, gateway);
        using var client = await AuthenticatedClientAsync(host.Factory);

        var id = await CreateTextScanAsync(client);
        var result = await WaitForFinalAsync(client, id, Wait);

        result.GetProperty("status").GetString().Should().Be("Failed");
        result.GetProperty("error").GetProperty("code").GetString().Should().Be(ErrorCodes.AiTimeout);
        gateway.Calls.Should().Be(1);
    }

    [Fact]
    public async Task Invalid_ai_schema_fails_as_internal_error_without_retry()
    {
        var cs = await _fixture.CreateMigratedDatabaseAsync();
        var gateway = new ScriptedAiGateway((_, _, _) => Task.FromResult(ValidRaw() with { Verdict = "Bogus" }));

        await using var host = CreateHost(cs, gateway);
        using var client = await AuthenticatedClientAsync(host.Factory);

        var id = await CreateTextScanAsync(client);
        var result = await WaitForFinalAsync(client, id, Wait);

        result.GetProperty("status").GetString().Should().Be("Failed");
        result.GetProperty("error").GetProperty("code").GetString().Should().Be(ErrorCodes.InternalError);
        gateway.Calls.Should().Be(1);
    }
}

public sealed class DeadlineTests : IClassFixture<SqlServerFixture>
{
    private readonly SqlServerFixture _fixture;

    public DeadlineTests(SqlServerFixture fixture)
    {
        _fixture = fixture;
    }

    [Fact]
    public async Task Stuck_scan_past_its_deadline_is_failed_by_the_sweeper_with_ai_timeout()
    {
        var cs = await _fixture.CreateMigratedDatabaseAsync();

        // الـ AI المزيّف بيتجاهل المهلة ويعلّق لحد الإلغاء، فالـ sweeper (كل 5s) هو اللي بيفشّل الفحص.
        var gateway = new ScriptedAiGateway(async (_, _, ct) =>
        {
            await Task.Delay(Timeout.Infinite, ct);
            return ValidRaw();
        });

        var settings = new Dictionary<string, string?> { ["Scan:DeadlineTextSeconds"] = "3" };

        await using var host = CreateHost(cs, gateway, settings);
        using var client = await AuthenticatedClientAsync(host.Factory);

        var id = await CreateTextScanAsync(client);
        var result = await WaitForFinalAsync(client, id, TimeSpan.FromSeconds(25));

        result.GetProperty("status").GetString().Should().Be("Failed");
        result.GetProperty("error").GetProperty("code").GetString().Should().Be(ErrorCodes.AiTimeout);
    }
}