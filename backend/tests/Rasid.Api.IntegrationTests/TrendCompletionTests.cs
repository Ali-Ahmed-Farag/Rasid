using Microsoft.Data.SqlClient;
using Microsoft.EntityFrameworkCore;
using Rasid.Api.IntegrationTests.Fixtures;
using Rasid.Api.IntegrationTests.TestSupport;
using Rasid.Application.Common;
using Rasid.Application.DTOs.Ai;
using Rasid.Application.Options;
using Rasid.Domain.Entities;
using Rasid.Domain.Enums;
using Rasid.Domain.ValueObjects;
using Rasid.Infrastructure.Services;
using static Rasid.Api.IntegrationTests.TestSupport.ClaimerHarness;
using static Rasid.Api.IntegrationTests.TestSupport.CompletionHarness;
using MsOptions = Microsoft.Extensions.Options.Options;

namespace Rasid.Api.IntegrationTests;

public sealed class TrendCompletionTests : IClassFixture<SqlServerFixture>
{
    private readonly SqlServerFixture _fixture;

    public TrendCompletionTests(SqlServerFixture fixture)
    {
        _fixture = fixture;
    }

    private async Task<(string Cs, Guid ScanId, ClaimerClock Clock)> ClaimedScanAsync(
        InputType inputType = InputType.Text,
        string content = "hello")
    {
        var cs = await _fixture.CreateMigratedDatabaseAsync();
        var userId = await SeedUserAsync(cs);
        var scan = Scan.Create(userId, inputType, content, null, Start, Start.AddSeconds(28));

        await using (var seed = SqlServerFixture.CreateContext(cs))
        {
            seed.Scans.Add(scan);
            seed.ScanJobs.Add(ScanJob.Create(scan.Id, null, Start));
            await seed.SaveChangesAsync();
        }

        var clock = new ClaimerClock(Start);

        await using var context = SqlServerFixture.CreateContext(cs);
        (await Create(context, clock).ClaimNextAsync("worker-1")).Should().NotBeNull();

        clock.UtcNow = Start.AddSeconds(5);

        return (cs, scan.Id, clock);
    }

    private static ValidatedAiResult WithLink(string link) =>
        SampleResult() with { Extracted = ExtractedData.Create(null, new[] { link }, null, null) };

    private static async Task AssertNothingWasWrittenAsync(string cs, Guid scanId)
    {
        await using var db = SqlServerFixture.CreateContext(cs);
        (await db.ScanResults.AnyAsync()).Should().BeFalse();
        (await db.ScanTrendFacts.AnyAsync()).Should().BeFalse();
        (await LoadScanAsync(cs, scanId)).Status.Should().Be(ScanStatus.Processing);
    }

    [Fact]
    public async Task A_completed_scan_is_counted_exactly_once()
    {
        var (cs, scanId, clock) = await ClaimedScanAsync();

        await using var context = SqlServerFixture.CreateContext(cs);
        var service = CreateCompletion(context, clock);
        (await service.CompleteAsync(scanId, "worker-1", SampleResult())).Should().BeTrue();
        (await service.CompleteAsync(scanId, "worker-1", SampleResult())).Should().BeFalse();

        await using var db = SqlServerFixture.CreateContext(cs);
        var fact = await db.ScanTrendFacts.SingleAsync();
        fact.Day.Should().Be(DateOnly.FromDateTime(Start));
        fact.Category.Should().Be(Category.Scam);
        fact.Verdict.Should().Be(Verdict.Dangerous);
        fact.Domain.Should().BeNull();
        var ledger = await db.TrendIngestionLedger.SingleAsync();
        ledger.KeyVersion.Should().Be(TestTrendKeys.Version);
        ledger.CommittedAt.Should().BeCloseTo(Start.AddSeconds(5), TimeSpan.FromMilliseconds(1));
    }

    [Theory]
    [InlineData(InputType.Link, "https://login.example.com/a", "https://other.org", "example.com")]
    [InlineData(InputType.Link, "http://192.168.1.10/a", "https://other.org", null)]
    [InlineData(InputType.Text, "hello", "https://www.other.org/x", "other.org")]
    public async Task The_domain_comes_from_the_right_link(
        InputType inputType,
        string content,
        string extracted,
        string? expected)
    {
        var (cs, scanId, clock) = await ClaimedScanAsync(inputType, content);

        await using var context = SqlServerFixture.CreateContext(cs);
        (await CreateCompletion(context, clock).CompleteAsync(scanId, "worker-1", WithLink(extracted))).Should().BeTrue();

        await using var db = SqlServerFixture.CreateContext(cs);
        (await db.ScanTrendFacts.SingleAsync()).Domain.Should().Be(expected);
    }

    [Fact]
    public async Task A_scan_counted_under_an_old_key_is_not_counted_again()
    {
        var (cs, scanId, clock) = await ClaimedScanAsync();
        var old = new DedupKeyService(MsOptions.Create(TestTrendKeys.Options())).Compute(scanId);

        await using (var seed = SqlServerFixture.CreateContext(cs))
        {
            seed.TrendIngestionLedger.Add(TrendIngestionLedger.Create(old.KeyVersion, old.Hash, Start));
            await seed.SaveChangesAsync();
        }

        var rotated = TestTrendKeys.Options();
        rotated.HmacKeys["v2"] = new string('u', TrendOptions.MinSecretLength);
        rotated.HmacCurrent = "v2";

        await using var context = SqlServerFixture.CreateContext(cs);
        var done = await CreateCompletion(context, clock, trends: rotated).CompleteAsync(scanId, "worker-1", SampleResult());

        done.Should().BeFalse();
        await AssertNothingWasWrittenAsync(cs, scanId);
    }

    [Fact]
    public async Task Without_keys_nothing_is_written()
    {
        var (cs, scanId, clock) = await ClaimedScanAsync();

        await using var context = SqlServerFixture.CreateContext(cs);
        var act = () => CreateCompletion(context, clock, trends: new TrendOptions())
            .CompleteAsync(scanId, "worker-1", SampleResult());

        await act.Should().ThrowAsync<InvalidOperationException>();
        await AssertNothingWasWrittenAsync(cs, scanId);
    }

    [Fact]
    public async Task A_failure_after_the_fact_is_saved_rolls_it_back()
    {
        var (cs, scanId, clock) = await ClaimedScanAsync();

        await using (var setup = SqlServerFixture.CreateContext(cs))
        {
            await setup.Database.ExecuteSqlRawAsync(
                "CREATE TRIGGER dbo.TR_Fail ON dbo.ScanJobs AFTER UPDATE AS THROW 50000, 'test', 1;");
        }

        await using var context = SqlServerFixture.CreateContext(cs);
        var act = () => CreateCompletion(context, clock).CompleteAsync(scanId, "worker-1", SampleResult());

        await act.Should().ThrowAsync<SqlException>();
        await AssertNothingWasWrittenAsync(cs, scanId);
        await using var db = SqlServerFixture.CreateContext(cs);
        (await db.TrendIngestionLedger.AnyAsync()).Should().BeFalse();
    }

    [Fact]
    public async Task A_failed_scan_is_not_counted()
    {
        var (cs, scanId, clock) = await ClaimedScanAsync();

        await using var context = SqlServerFixture.CreateContext(cs);
        (await CreateCompletion(context, clock).FailAsync(scanId, "worker-1", ErrorCodes.AiTimeout)).Should().BeTrue();

        await using var db = SqlServerFixture.CreateContext(cs);
        (await db.ScanTrendFacts.AnyAsync()).Should().BeFalse();
        (await db.TrendIngestionLedger.AnyAsync()).Should().BeFalse();
    }
}
