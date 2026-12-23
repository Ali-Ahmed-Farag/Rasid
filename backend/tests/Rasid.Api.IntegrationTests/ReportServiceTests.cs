using Microsoft.EntityFrameworkCore;
using Rasid.Api.IntegrationTests.Fixtures;
using Rasid.Api.IntegrationTests.TestSupport;
using Rasid.Application.Common;
using Rasid.Application.Common.Exceptions;
using Rasid.Application.DTOs.Reports;
using Rasid.Application.Interfaces;
using Rasid.Application.Services;
using Rasid.Application.Validators;
using Rasid.Domain.Entities;
using Rasid.Domain.Enums;
using Rasid.Domain.ValueObjects;
using Rasid.Infrastructure.Persistence;

namespace Rasid.Api.IntegrationTests;

[Collection(SqlServerCollection.Name)]
public sealed class ReportServiceTests
{
    private const string Phone = "01012345678";

    private static readonly DateTime Now = new(2026, 12, 24, 10, 0, 0, DateTimeKind.Utc);

    private readonly SqlServerFixture _fixture;

    public ReportServiceTests(SqlServerFixture fixture)
    {
        _fixture = fixture;
    }

    /// <summary>Replaces the phone number. The optional hook runs once, in the middle of a request.</summary>
    private sealed class StubScrubber(Action? onFirstCall = null) : IScrubber
    {
        private Action? _hook = onFirstCall;

        public ScrubResult Scrub(string text)
        {
            var hook = _hook;
            _hook = null;
            hook?.Invoke();

            return new ScrubResult(text.Replace(Phone, "[PHONE]"), "test");
        }
    }

    private sealed class FailingScrubber : IScrubber
    {
        public ScrubResult Scrub(string text) => throw new ScrubFailedException();
    }

    private static ReportService Service(AppDbContext db, Guid userId, IScrubber? scrubber = null) => new(
        db,
        new TestCurrentUser { UserId = userId, Role = UserRole.User },
        new FakeClock(Now),
        scrubber ?? new StubScrubber(),
        new CreateReportRequestValidator(),
        new PageQueryValidator());

    private async Task<(string Connection, Guid UserId)> ArrangeAsync()
    {
        var connection = await _fixture.CreateMigratedDatabaseAsync();

        return (connection, await AddUserAsync(connection));
    }

    private static async Task<Guid> AddUserAsync(string connection)
    {
        var user = User.Create($"{Guid.NewGuid():N}@example.com", "Ali", "hash", Now);

        await using var db = SqlServerFixture.CreateContext(connection);
        db.Users.Add(user);
        await db.SaveChangesAsync();

        return user.Id;
    }

    private static async Task<Guid> AddScanAsync(
        string connection,
        Guid userId,
        InputType inputType = InputType.Text,
        string? content = "call 01012345678 to claim your prize",
        string? ocrText = null,
        bool completed = true)
    {
        var scan = Scan.Create(
            userId,
            inputType,
            inputType == InputType.Image ? null : content,
            inputType == InputType.Image ? "temp-file" : null,
            Now,
            Now.AddSeconds(30));

        await using var db = SqlServerFixture.CreateContext(connection);
        db.Scans.Add(scan);

        if (completed)
        {
            scan.StartProcessing();
            scan.Complete(Now.AddSeconds(5));

            db.ScanResults.Add(ScanResult.Create(
                scan.Id,
                Verdict.Dangerous,
                Category.Scam,
                0.9m,
                LocalizedText.Bilingual($"ملخص {Phone}", $"summary {Phone}"),
                [],
                ExtractedData.Create(null, ["https://fake.example/a"], [Phone], null),
                AgentStatuses.All(AgentStatus.Succeeded),
                ocrText));
            db.Evidence.Add(Evidence.Create(scan.Id, SourceType.ModelAnalysis, "analysis", null, 0));
        }

        await db.SaveChangesAsync();

        return scan.Id;
    }

    private static async Task<List<Report>> ReportsAsync(string connection)
    {
        await using var db = SqlServerFixture.CreateContext(connection);

        return await db.Reports.AsNoTracking().ToListAsync();
    }

    private static CreateReportRequest ForScan(Guid scanId) => new(scanId, null, true);

    [Theory]
    [InlineData(InputType.Text)]
    [InlineData(InputType.Link)]
    [InlineData(InputType.Image)]
    public async Task A_completed_scan_is_reported_with_scrubbed_text_and_snapshot(InputType inputType)
    {
        var (connection, userId) = await ArrangeAsync();
        var content = inputType == InputType.Link ? $"https://fake.example/?p={Phone}" : $"text {Phone}";
        var scanId = await AddScanAsync(connection, userId, inputType, content, ocrText: $"ocr {Phone}");

        await using var db = SqlServerFixture.CreateContext(connection);
        var created = await Service(db, userId).CreateAsync(ForScan(scanId));

        created.Status.Should().Be(ReportStatus.PendingReview);
        created.CreatedAt.Should().Be(Now);

        var report = (await ReportsAsync(connection)).Single();
        report.ScanId.Should().Be(scanId);
        report.Category.Should().Be(Category.Scam);
        report.CleanedText.Should().Contain("[PHONE]").And.NotContain(Phone);

        if (inputType == InputType.Image)
        {
            report.CleanedText.Should().Be("ocr [PHONE]");
        }

        report.AnalysisSnapshotJson.Should().NotContain(Phone);
        ReportSnapshot.FromJson(report.AnalysisSnapshotJson!).Links.Should().Equal("fake.example");
    }

    [Fact]
    public async Task A_direct_text_report_has_no_snapshot_and_no_category()
    {
        var (connection, userId) = await ArrangeAsync();

        await using var db = SqlServerFixture.CreateContext(connection);
        await Service(db, userId).CreateAsync(new CreateReportRequest(null, $"  send money to {Phone}  ", true));

        var report = (await ReportsAsync(connection)).Single();
        report.CleanedText.Should().Be("send money to [PHONE]");
        report.ScanId.Should().BeNull();
        report.Category.Should().BeNull();
        report.AnalysisSnapshotJson.Should().BeNull();
    }

    [Fact]
    public async Task Text_longer_than_4000_is_cut()
    {
        var (connection, userId) = await ArrangeAsync();
        var scanId = await AddScanAsync(connection, userId, InputType.Image, ocrText: new string('a', 4500));

        await using var db = SqlServerFixture.CreateContext(connection);
        await Service(db, userId).CreateAsync(ForScan(scanId));

        (await ReportsAsync(connection)).Single().CleanedText.Should().HaveLength(4000);
    }

    [Fact]
    public async Task Another_users_scan_is_not_found()
    {
        var (connection, owner) = await ArrangeAsync();
        var other = await AddUserAsync(connection);
        var scanId = await AddScanAsync(connection, owner);

        await using var db = SqlServerFixture.CreateContext(connection);
        var act = () => Service(db, other).CreateAsync(ForScan(scanId));

        await act.Should().ThrowAsync<NotFoundException>();
    }

    [Fact]
    public async Task Unfinished_duplicate_and_textless_scans_are_conflicts()
    {
        var (connection, userId) = await ArrangeAsync();
        var pending = await AddScanAsync(connection, userId, completed: false);
        var emptyImage = await AddScanAsync(connection, userId, InputType.Image, ocrText: "  ");
        var reported = await AddScanAsync(connection, userId);

        await using var db = SqlServerFixture.CreateContext(connection);
        var service = Service(db, userId);
        await service.CreateAsync(ForScan(reported));

        var messages = new List<string>();

        foreach (var scanId in new[] { pending, emptyImage, reported })
        {
            var act = () => service.CreateAsync(ForScan(scanId));
            messages.Add((await act.Should().ThrowAsync<ConflictException>()).Which.Message);
        }

        messages.Should().OnlyHaveUniqueItems();
        (await ReportsAsync(connection)).Should().ContainSingle();
    }

    [Fact]
    public async Task A_duplicate_that_wins_the_race_is_a_conflict()
    {
        var (connection, userId) = await ArrangeAsync();
        var scanId = await AddScanAsync(connection, userId);

        var scrubber = new StubScrubber(() =>
        {
            using var other = SqlServerFixture.CreateContext(connection);
            other.Reports.Add(Report.Create(userId, scanId, "first", null, null, true, Now));
            other.SaveChanges();
        });

        await using var db = SqlServerFixture.CreateContext(connection);
        var act = () => Service(db, userId, scrubber).CreateAsync(ForScan(scanId));

        await act.Should().ThrowAsync<ConflictException>();
        (await ReportsAsync(connection)).Should().ContainSingle();
    }

    [Fact]
    public async Task A_scan_deleted_during_the_request_is_not_found()
    {
        var (connection, userId) = await ArrangeAsync();
        var scanId = await AddScanAsync(connection, userId);

        var scrubber = new StubScrubber(() =>
        {
            using var other = SqlServerFixture.CreateContext(connection);
            other.Scans.Where(x => x.Id == scanId).ExecuteDelete();
        });

        await using var db = SqlServerFixture.CreateContext(connection);
        var act = () => Service(db, userId, scrubber).CreateAsync(ForScan(scanId));

        await act.Should().ThrowAsync<NotFoundException>();
        (await ReportsAsync(connection)).Should().BeEmpty();
    }

    [Fact]
    public async Task A_scrub_failure_saves_nothing()
    {
        var (connection, userId) = await ArrangeAsync();
        var scanId = await AddScanAsync(connection, userId);

        await using var db = SqlServerFixture.CreateContext(connection);
        var service = Service(db, userId, new FailingScrubber());

        var fromScan = () => service.CreateAsync(ForScan(scanId));
        var fromText = () => service.CreateAsync(new CreateReportRequest(null, "a long enough text", true));

        await fromScan.Should().ThrowAsync<ScrubFailedException>();
        await fromText.Should().ThrowAsync<ScrubFailedException>();
        (await ReportsAsync(connection)).Should().BeEmpty();
    }

    [Fact]
    public async Task Mine_lists_own_reports_newest_first_without_ingested_ones()
    {
        var (connection, userId) = await ArrangeAsync();
        var other = await AddUserAsync(connection);
        var reviewer = Guid.NewGuid();

        var ingested = Report.Create(userId, null, "ingested", Category.Scam, null, true, Now);
        ingested.Accept(reviewer, null, null, Now);
        ingested.MarkIngested("v1");

        var rejected = Report.Create(userId, null, "rejected", null, null, true, Now);
        rejected.Reject(reviewer, Now.AddMinutes(1));

        var newer = Report.Create(userId, null, "newer", null, null, true, Now.AddMinutes(2));
        var foreign = Report.Create(other, null, "foreign", null, null, true, Now);

        await using (var write = SqlServerFixture.CreateContext(connection))
        {
            write.Reports.AddRange(ingested, rejected, newer, foreign);
            await write.SaveChangesAsync();
        }

        await using var db = SqlServerFixture.CreateContext(connection);
        var page = await Service(db, userId).ListMineAsync(new PageQuery(1, 20));

        page.Total.Should().Be(2);
        page.Items.Select(x => x.Id).Should().Equal(newer.Id, rejected.Id);
        page.Items[1].Status.Should().Be(ReportStatus.Rejected);
        page.Items[1].ReviewedAt.Should().Be(Now.AddMinutes(1));
    }

    [Fact]
    public void The_service_has_no_logger_so_report_text_cannot_be_logged_by_it()
    {
        typeof(ReportService).GetConstructors().Single().GetParameters()
            .Should().NotContain(p => p.ParameterType.Name.StartsWith("ILogger", StringComparison.Ordinal));
    }
}
