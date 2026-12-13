using Microsoft.EntityFrameworkCore;
using Rasid.Api.IntegrationTests.Fixtures;
using Rasid.Api.IntegrationTests.TestSupport;
using Rasid.Application.Common;
using Rasid.Application.Interfaces;
using Rasid.Domain.Entities;
using Rasid.Domain.Enums;
using WireMock.RequestBuilders;
using WireMock.ResponseBuilders;
using WireMock.Server;
using static Rasid.Api.IntegrationTests.TestSupport.ClaimerHarness;
using static Rasid.Api.IntegrationTests.TestSupport.PipelineHarness;

namespace Rasid.Api.IntegrationTests;

/// <summary>مسار الصورة: Scan + ملف ← الـ Worker ← الـ AI ← الحالة النهائية (الـ endpoint نفسه في P5).</summary>
public sealed class ImagePipelineTests : IClassFixture<SqlServerFixture>, IDisposable
{
    private static readonly TimeSpan Wait = TimeSpan.FromSeconds(30);

    private readonly SqlServerFixture _fixture;
    private readonly string _directory = Path.Combine(Path.GetTempPath(), "rasid-tests-" + Guid.NewGuid().ToString("N"));

    public ImagePipelineTests(SqlServerFixture fixture)
    {
        _fixture = fixture;
        Directory.CreateDirectory(_directory);
    }

    public void Dispose()
    {
        if (Directory.Exists(_directory))
        {
            Directory.Delete(_directory, true);
        }
    }

    private async Task<Guid> SeedImageScanAsync(string cs, int deadlineSeconds = 85)
    {
        using var content = new MemoryStream(new byte[] { 0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A, 0, 0, 0, 13 });
        var fileRef = await TestFiles.CreateStore(_directory).SaveAsync(content, CancellationToken.None);

        await using var context = SqlServerFixture.CreateContext(cs);
        var userId = await context.Users.Where(x => x.Email.StartsWith("pipeline-")).Select(x => x.Id).SingleAsync();

        var now = DateTime.UtcNow;
        var scan = Scan.Create(userId, InputType.Image, null, fileRef, now, now.AddSeconds(deadlineSeconds));
        context.Scans.Add(scan);
        context.ScanJobs.Add(ScanJob.Create(scan.Id, fileRef, now));
        await context.SaveChangesAsync();

        return scan.Id;
    }

    // المسح بيحصل بعد الـ commit، فممكن يتأخر لحظة عن ظهور الحالة.
    private async Task WaitForNoFilesAsync()
    {
        var until = DateTime.UtcNow + TimeSpan.FromSeconds(5);

        while (Directory.GetFiles(_directory).Length > 0 && DateTime.UtcNow < until)
        {
            await Task.Delay(100);
        }

        Directory.GetFiles(_directory).Should().BeEmpty();
    }

    private AuthApiFactory CreateWireMockHost(string cs, WireMockServer server) =>
        new(cs, settings: new Dictionary<string, string?>
        {
            ["Workers:Enabled"] = "true",
            ["RASID_TEMP_DIR"] = _directory,
            ["RASID_AI_BASE_URL"] = server.Url,
            ["RASID_AI_SERVICE_KEY"] = "test-service-key",
        });

    private static void Respond(WireMockServer server, string body) =>
        server
            .Given(Request.Create().WithPath("/v1/analyze/image").UsingPost())
            .RespondWith(Response.Create().WithStatusCode(200).WithHeader("Content-Type", "application/json").WithBody(body));

    [Fact]
    public async Task Image_scan_completes_stores_ocr_text_internally_and_deletes_the_file()
    {
        const string ocr = "SECRET-OCR-TEXT";

        var cs = await _fixture.CreateMigratedDatabaseAsync();
        using var server = WireMockServer.Start();
        Respond(server, """
            {
              "verdict": "Safe", "category": "Normal", "confidence": 0.9,
              "summary": "ملخص", "reasons": [], "sources": [],
              "extracted": { "claims": [], "links": [], "phones": [], "entities": [] },
              "agents": { "messageAnalyzer": "Succeeded", "linkChecker": "Succeeded", "factResearcher": "Succeeded", "verdictWriter": "Succeeded" },
              "ocrText": "SECRET-OCR-TEXT"
            }
            """);

        await using var factory = CreateWireMockHost(cs, server);
        using var client = await AuthenticatedClientAsync(factory);

        var id = await SeedImageScanAsync(cs);
        var result = await WaitForFinalAsync(client, id, Wait);

        result.GetProperty("status").GetString().Should().Be("Completed");
        result.GetRawText().Should().NotContain(ocr);

        await using var context = SqlServerFixture.CreateContext(cs);
        (await context.ScanResults.AsNoTracking().SingleAsync(x => x.ScanId == id)).OcrText.Should().Be(ocr);

        await WaitForNoFilesAsync();
    }

    [Fact]
    public async Task Empty_ocr_completes_as_unsure()
    {
        var cs = await _fixture.CreateMigratedDatabaseAsync();
        using var server = WireMockServer.Start();
        Respond(server, """
            {
              "verdict": "Unsure", "category": null, "confidence": 0,
              "summary": "مفيش نص واضح في الصورة.", "reasons": [], "sources": [],
              "extracted": { "claims": [], "links": [], "phones": [], "entities": [] },
              "agents": { "messageAnalyzer": "Skipped", "linkChecker": "Skipped", "factResearcher": "Skipped", "verdictWriter": "Skipped" },
              "ocrText": ""
            }
            """);

        await using var factory = CreateWireMockHost(cs, server);
        using var client = await AuthenticatedClientAsync(factory);

        var result = await WaitForFinalAsync(client, await SeedImageScanAsync(cs), Wait);

        result.GetProperty("status").GetString().Should().Be("Completed");
        result.GetProperty("verdict").GetString().Should().Be("Unsure");
    }

    [Fact]
    public async Task Image_past_its_deadline_fails_with_ai_timeout_and_deletes_the_file()
    {
        var cs = await _fixture.CreateMigratedDatabaseAsync();
        var gateway = new ScriptedAiGateway(async (_, _, ct) =>
        {
            await Task.Delay(Timeout.Infinite, ct);
            return ValidRaw();
        });

        await using var host = CreateHost(cs, gateway, new Dictionary<string, string?> { ["RASID_TEMP_DIR"] = _directory });
        using var client = await AuthenticatedClientAsync(host.Factory);

        var result = await WaitForFinalAsync(client, await SeedImageScanAsync(cs, deadlineSeconds: 4), Wait);

        result.GetProperty("status").GetString().Should().Be("Failed");
        result.GetProperty("error").GetProperty("code").GetString().Should().Be(ErrorCodes.AiTimeout);
        await WaitForNoFilesAsync();
    }

    [Fact]
    public async Task Two_images_are_never_processed_at_the_same_time()
    {
        var cs = await _fixture.CreateMigratedDatabaseAsync();
        var running = 0;
        var overlapped = false;
        var gateway = new ScriptedAiGateway(async (_, _, ct) =>
        {
            if (Interlocked.Increment(ref running) > 1)
            {
                overlapped = true;
            }

            await Task.Delay(TimeSpan.FromSeconds(2), ct);
            Interlocked.Decrement(ref running);
            return ValidRaw();
        });

        await using var host = CreateHost(cs, gateway, new Dictionary<string, string?> { ["RASID_TEMP_DIR"] = _directory });
        using var client = await AuthenticatedClientAsync(host.Factory);

        var first = await SeedImageScanAsync(cs);
        var second = await SeedImageScanAsync(cs);

        await WaitForFinalAsync(client, first, Wait);
        await WaitForFinalAsync(client, second, Wait);

        gateway.Calls.Should().Be(2);
        overlapped.Should().BeFalse();
    }

    [Fact]
    public async Task Claim_filter_separates_image_jobs_from_text_jobs()
    {
        var cs = await _fixture.CreateMigratedDatabaseAsync();
        var userId = await SeedUserAsync(cs);
        var text = await SeedScanAsync(cs, userId, Start);
        var clock = new ClaimerClock(Start);

        await using var context = SqlServerFixture.CreateContext(cs);
        var image = Scan.Create(userId, InputType.Image, null, Guid.NewGuid().ToString("N"), Start, Start.AddSeconds(85));
        context.Scans.Add(image);
        context.ScanJobs.Add(ScanJob.Create(image.Id, image.TempFileRef, Start));
        await context.SaveChangesAsync();

        var claimer = Create(context, clock);

        (await claimer.ClaimNextAsync("w1", ClaimFilter.Image))!.ScanId.Should().Be(image.Id);
        (await claimer.ClaimNextAsync("w2", ClaimFilter.Image)).Should().BeNull();
        (await claimer.ClaimNextAsync("w3", ClaimFilter.TextAndLink))!.ScanId.Should().Be(text.ScanId);
    }
}
