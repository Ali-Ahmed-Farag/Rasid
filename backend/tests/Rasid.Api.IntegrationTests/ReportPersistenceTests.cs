using Microsoft.Data.SqlClient;
using Microsoft.EntityFrameworkCore;
using Rasid.Api.IntegrationTests.Fixtures;
using Rasid.Domain.Entities;
using Rasid.Domain.Enums;

namespace Rasid.Api.IntegrationTests;

public sealed class ReportPersistenceTests : IClassFixture<SqlServerFixture>
{
    private static readonly DateTime Now = new(2026, 12, 23, 12, 0, 0, DateTimeKind.Utc);

    private readonly SqlServerFixture _fixture;

    public ReportPersistenceTests(SqlServerFixture fixture)
    {
        _fixture = fixture;
    }

    [Fact]
    public async Task Report_round_trips_with_a_row_version()
    {
        var (connectionString, _, _, report) = await SeedAsync();

        await using var read = SqlServerFixture.CreateContext(connectionString);
        var loaded = await read.Reports.AsNoTracking().SingleAsync(x => x.Id == report.Id);

        loaded.Status.Should().Be(ReportStatus.PendingReview);
        loaded.Category.Should().Be(Category.Scam);
        loaded.CleanedText.Should().Be("cleaned");
        loaded.RowVersion.Should().NotBeEmpty();
    }

    [Fact]
    public async Task The_same_user_and_scan_cannot_be_reported_twice()
    {
        var (connectionString, user, scan, _) = await SeedAsync();

        await using var context = SqlServerFixture.CreateContext(connectionString);
        context.Reports.Add(NewReport(user.Id, scan.Id));

        Func<Task> act = () => context.SaveChangesAsync();

        await act.Should().ThrowAsync<DbUpdateException>();
    }

    [Fact]
    public async Task Direct_text_reports_are_not_limited_by_the_unique_index()
    {
        var (connectionString, user, _, _) = await SeedAsync();

        await using var context = SqlServerFixture.CreateContext(connectionString);
        context.Reports.AddRange(NewReport(user.Id, null), NewReport(user.Id, null));
        await context.SaveChangesAsync();

        (await context.Reports.CountAsync()).Should().Be(3);
    }

    [Fact]
    public async Task Deleting_the_scan_keeps_the_report_without_the_reference()
    {
        var (connectionString, _, scan, report) = await SeedAsync();

        await using (var delete = SqlServerFixture.CreateContext(connectionString))
        {
            delete.Scans.Remove(await delete.Scans.SingleAsync(x => x.Id == scan.Id));
            await delete.SaveChangesAsync();
        }

        await using var read = SqlServerFixture.CreateContext(connectionString);
        var loaded = await read.Reports.AsNoTracking().SingleAsync(x => x.Id == report.Id);

        loaded.ScanId.Should().BeNull();
        loaded.CleanedText.Should().Be("cleaned");
    }

    [Fact]
    public async Task A_user_with_reports_cannot_be_deleted_directly()
    {
        var (connectionString, user, _, _) = await SeedAsync();

        await using var context = SqlServerFixture.CreateContext(connectionString);
        context.Users.Remove(await context.Users.SingleAsync(x => x.Id == user.Id));

        Func<Task> act = () => context.SaveChangesAsync();

        await act.Should().ThrowAsync<DbUpdateException>();
    }

    [Fact]
    public async Task Deleting_a_report_cascades_to_its_decisions()
    {
        var (connectionString, _, _, report) = await SeedAsync();

        await using (var review = SqlServerFixture.CreateContext(connectionString))
        {
            var entity = await review.Reports.SingleAsync(x => x.Id == report.Id);
            review.ReviewDecisions.Add(entity.Accept(Guid.NewGuid(), null, null, Now));
            await review.SaveChangesAsync();
        }

        await using (var delete = SqlServerFixture.CreateContext(connectionString))
        {
            delete.Reports.Remove(await delete.Reports.SingleAsync(x => x.Id == report.Id));
            await delete.SaveChangesAsync();
        }

        await using var read = SqlServerFixture.CreateContext(connectionString);
        (await read.ReviewDecisions.CountAsync()).Should().Be(0);
    }

    [Fact]
    public async Task Two_concurrent_reviews_only_one_wins()
    {
        var (connectionString, _, _, report) = await SeedAsync();

        await using var first = SqlServerFixture.CreateContext(connectionString);
        await using var second = SqlServerFixture.CreateContext(connectionString);

        var firstCopy = await first.Reports.SingleAsync(x => x.Id == report.Id);
        var secondCopy = await second.Reports.SingleAsync(x => x.Id == report.Id);

        first.ReviewDecisions.Add(firstCopy.Accept(Guid.NewGuid(), null, null, Now));
        second.ReviewDecisions.Add(secondCopy.Reject(Guid.NewGuid(), Now));

        await first.SaveChangesAsync();
        Func<Task> act = () => second.SaveChangesAsync();

        await act.Should().ThrowAsync<DbUpdateConcurrencyException>();

        await using var read = SqlServerFixture.CreateContext(connectionString);
        (await read.ReviewDecisions.CountAsync()).Should().Be(1);
        (await read.Reports.AsNoTracking().SingleAsync()).Status.Should().Be(ReportStatus.Accepted);
    }

    [Fact]
    public async Task Check_constraints_reject_invalid_values()
    {
        var (connectionString, _, _, report) = await SeedAsync();

        await using var context = SqlServerFixture.CreateContext(connectionString);

        Func<Task> status = () => context.Database.ExecuteSqlInterpolatedAsync(
            $"UPDATE dbo.Reports SET Status = N'Bogus' WHERE Id = {report.Id}");
        Func<Task> category = () => context.Database.ExecuteSqlInterpolatedAsync(
            $"UPDATE dbo.Reports SET Category = N'Bogus' WHERE Id = {report.Id}");
        Func<Task> consent = () => context.Database.ExecuteSqlInterpolatedAsync(
            $"UPDATE dbo.Reports SET ConsentGiven = 0 WHERE Id = {report.Id}");
        Func<Task> ingestion = () => context.Database.ExecuteSqlInterpolatedAsync(
            $"UPDATE dbo.Reports SET IngestionState = N'Bogus' WHERE Id = {report.Id}");
        Func<Task> decision = () => context.Database.ExecuteSqlInterpolatedAsync(
            $"INSERT INTO dbo.ReviewDecisions (Id, ReportId, ReviewerId, Decision, DecidedAt) VALUES ({Guid.NewGuid()}, {report.Id}, {Guid.NewGuid()}, N'Bogus', {Now})");

        await status.Should().ThrowAsync<SqlException>();
        await category.Should().ThrowAsync<SqlException>();
        await consent.Should().ThrowAsync<SqlException>();
        await ingestion.Should().ThrowAsync<SqlException>();
        await decision.Should().ThrowAsync<SqlException>();
    }

    private static Report NewReport(Guid userId, Guid? scanId) =>
        Report.Create(userId, scanId, "cleaned", Category.Scam, null, true, Now);

    private async Task<(string ConnectionString, User User, Scan Scan, Report Report)> SeedAsync()
    {
        var connectionString = await _fixture.CreateMigratedDatabaseAsync();

        var user = User.Create("reports@example.com", "Ali", "hash", Now);
        var scan = Scan.Create(user.Id, InputType.Text, "hello", null, Now, Now.AddSeconds(28));
        var report = NewReport(user.Id, scan.Id);

        await using var context = SqlServerFixture.CreateContext(connectionString);
        context.Users.Add(user);
        context.Scans.Add(scan);
        context.Reports.Add(report);
        await context.SaveChangesAsync();

        return (connectionString, user, scan, report);
    }
}
