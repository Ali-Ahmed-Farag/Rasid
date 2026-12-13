using System.Net.Http.Headers;
using System.Text;
using System.Text.Json;
using Microsoft.AspNetCore.Mvc.Testing;
using Microsoft.AspNetCore.TestHost;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.DependencyInjection.Extensions;
using Rasid.Application.DTOs.Ai;
using Rasid.Application.Interfaces;

namespace Rasid.Api.IntegrationTests.TestSupport;

/// <summary>IAiGateway مزيّف بسكريبت: بيتحكم في الرد حسب رقم النداء.</summary>
internal sealed class ScriptedAiGateway : IAiGateway
{
    private readonly Func<int, TimeSpan, CancellationToken, Task<AiAnalysisResult>> _handler;
    private int _calls;

    public ScriptedAiGateway(Func<int, TimeSpan, CancellationToken, Task<AiAnalysisResult>> handler)
    {
        _handler = handler;
    }

    public int Calls => Volatile.Read(ref _calls);

    public Task<AiAnalysisResult> AnalyzeTextAsync(string content, Guid requestId, TimeSpan timeout, CancellationToken cancellationToken = default) =>
        _handler(Interlocked.Increment(ref _calls), timeout, cancellationToken);

    public Task<AiAnalysisResult> AnalyzeLinkAsync(string url, Guid requestId, TimeSpan timeout, CancellationToken cancellationToken = default) =>
        _handler(Interlocked.Increment(ref _calls), timeout, cancellationToken);

    public Task<AiAnalysisResult> AnalyzeImageAsync(Stream image, string contentType, Guid requestId, TimeSpan timeout, CancellationToken cancellationToken = default) =>
        _handler(Interlocked.Increment(ref _calls), timeout, cancellationToken);

    public Task<AiHealthDto> GetHealthAsync(CancellationToken cancellationToken = default) =>
        Task.FromResult(new AiHealthDto("ok", "stub"));
}

internal sealed class PipelineHost : IAsyncDisposable
{
    private readonly AuthApiFactory _base;

    public PipelineHost(AuthApiFactory baseFactory, WebApplicationFactory<Program> factory)
    {
        _base = baseFactory;
        Factory = factory;
    }

    public WebApplicationFactory<Program> Factory { get; }

    public async ValueTask DisposeAsync()
    {
        await Factory.DisposeAsync();
        await _base.DisposeAsync();
    }
}

internal static class PipelineHarness
{
    public static AiAnalysisResult ValidRaw() => new(
        "Safe",
        "Normal",
        0.9m,
        JsonSerializer.SerializeToElement("ملخص"),
        Array.Empty<JsonElement>(),
        new AiSourceDto?[] { new AiSourceDto("ModelAnalysis", "تحليل النظام", null) },
        new AiExtractedDto(Array.Empty<string?>(), Array.Empty<string?>(), Array.Empty<string?>(), Array.Empty<string?>()),
        new AiAgentsDto("Succeeded", "Succeeded", "Succeeded", "Succeeded"),
        null);

    public static PipelineHost CreateHost(string connectionString, ScriptedAiGateway gateway, IDictionary<string, string?>? extra = null)
    {
        var settings = new Dictionary<string, string?> { ["Workers:Enabled"] = "true" };

        if (extra is not null)
        {
            foreach (var (key, value) in extra)
            {
                settings[key] = value;
            }
        }

        var baseFactory = new AuthApiFactory(connectionString, settings: settings);

        var factory = baseFactory.WithWebHostBuilder(builder => builder.ConfigureTestServices(services =>
        {
            services.RemoveAll<IAiGateway>();
            services.AddSingleton<IAiGateway>(gateway);
        }));

        return new PipelineHost(baseFactory, factory);
    }

    public static async Task<HttpClient> AuthenticatedClientAsync(WebApplicationFactory<Program> factory)
    {
        var client = factory.CreateClient();

        var body = JsonSerializer.Serialize(new
        {
            email = $"pipeline-{Guid.NewGuid():N}@example.com",
            password = "Passw0rdX",
            displayName = "Ali",
        });

        using var response = await client.PostAsync("/api/auth/register", Json(body));
        response.EnsureSuccessStatusCode();

        using var doc = JsonDocument.Parse(await response.Content.ReadAsStringAsync());
        var token = doc.RootElement.GetProperty("accessToken").GetString();

        client.DefaultRequestHeaders.Authorization = new AuthenticationHeaderValue("Bearer", token);

        return client;
    }

    public static async Task<Guid> CreateTextScanAsync(HttpClient client)
    {
        using var response = await client.PostAsync("/api/scans", Json("""{"inputType":"Text","content":"hello"}"""));
        response.EnsureSuccessStatusCode();

        using var doc = JsonDocument.Parse(await response.Content.ReadAsStringAsync());

        return doc.RootElement.GetProperty("id").GetGuid();
    }

    /// <summary>polling لحد حالة نهائية. بيرمي لو عدّى الوقت.</summary>
    public static async Task<JsonElement> WaitForFinalAsync(HttpClient client, Guid scanId, TimeSpan timeout)
    {
        var until = DateTime.UtcNow + timeout;

        while (DateTime.UtcNow < until)
        {
            using var response = await client.GetAsync($"/api/scans/{scanId}");
            response.EnsureSuccessStatusCode();

            using var doc = JsonDocument.Parse(await response.Content.ReadAsStringAsync());
            var root = doc.RootElement.Clone();
            var status = root.GetProperty("status").GetString();

            if (status is "Completed" or "Failed" or "Cancelled")
            {
                return root;
            }

            await Task.Delay(300);
        }

        throw new TimeoutException("The scan did not reach a final state in time.");
    }

    private static StringContent Json(string body) => new(body, Encoding.UTF8, "application/json");
}
