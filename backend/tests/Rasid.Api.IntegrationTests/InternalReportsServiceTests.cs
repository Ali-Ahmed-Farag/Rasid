using Microsoft.EntityFrameworkCore;
using Rasid.Api.IntegrationTests.Fixtures;
using Rasid.Application.Common.Exceptions;
using Rasid.Application.DTOs.Internal;
using Rasid.Application.Services;
using Rasid.Application.Validators;
using Rasid.Domain.Entities;
using Rasid.Domain.Enums;
using Rasid.Infrastructure.Persistence;

namespace Rasid.Api.IntegrationTests;

public sealed class InternalReportsServiceTests : IClassFixture<SqlServerFixture>
{
    private const string Version = "ds-2026-12-24";

    private static readonly DateTime Now = new(2026, 12, 24, 10, 0, 0, DateTimeKind.Utc);

    private readonly SqlServerFixture _fixture;

    public InternalReportsServiceTests(SqlServerFixture fixture)
    {
        _fixture = fixture;
    }

    private static InternalReportsService Service(AppDbContext db) => new(db, new ReportOutcomeRequestValidator());

    private async Task<(string Connection, Guid UserId)> ArrangeAsync()
    {
        var connection = await _fixture.CreateMigratedDatabaseAsync();
        var user = User.Create($"{Guid.NewGuid():N}@example.com", "Ali", "hash", Now);

        await using var db = SqlServerFixture.CreateContext(connection);
        db.Users.Add(user);
        await db.SaveChangesAsync();

        return (connection, user.Id);
    }

    private static async Task<Guid> AddReportAsync(
        string connection,
        Guid userId,
        ReportStatus status = ReportStatus.Accepted,
        DateTime? reviewedAt = null)
    {
        var report = Report.Create(userId, null, "some report text", Category.Scam, null, true, Now);

        await using var db = SqlServerFixture.CreateContext(connection);
        db.Reports.Add(report);

        if (status == ReportStatus.Accepted)
        {
            db.ReviewDecisions.Add(report.Accept(Guid.NewGuid(), null, "note", reviewedAt ?? Now));
        }
        else if (status == ReportStatus.Rejected)
        {
            db.ReviewDecisions.Add(report.Reject(Guid.NewGuid(), reviewedAt ?? Now));
        }

        await db.SaveChangesAsync();

        return report.Id;
    }

    private static async Task SendAsync(string connection, Guid id, ReportOutcome outcome, string? version = Version)
    {
        await using var db = SqlServerFixture.CreateContext(connection);
        await Service(db).SetOutcomeAsync(id, new ReportOutcomeRequest(outcome, version));
    }

    [Fact]
    public async Task Only_accepted_waiting_reports_are_returned_oldest_first_with_the_remaining_count()
    {
        var (connection, userId) = await ArrangeAsync();
        var newer = await AddReportAsync(connection, userId, reviewedAt: Now);
        var older = await AddReportAsync(connection, userId, reviewedAt: Now.AddHours(-1));
        var ingested = await AddReportAsync(connection, userId, reviewedAt: Now.AddHours(-2));
        await AddReportAsync(connection, userId, ReportStatus.PendingReview);
        await AddReportAsync(connection, userId, ReportStatus.Rejected);
        await SendAsync(connection, ingested, ReportOutcome.Ingested);

        await using var db = SqlServerFixture.CreateContext(connection);

        var all = await Service(db).GetAcceptedAsync(500);
        all.Items.Select(x => x.ReportId).Should().Equal(older, newer);
        all.PendingCount.Should().Be(0);

        var first = await Service(db).GetAcceptedAsync(1);
        first.Items.Select(x => x.ReportId).Should().Equal(older);
        first.PendingCount.Should().Be(1);
    }

    [Theory]
    [InlineData(0)]
    [InlineData(-1)]
    [InlineData(501)]
    public async Task A_limit_out_of_range_is_a_validation_error(int limit)
    {
        var (connection, _) = await ArrangeAsync();

        await using var db = SqlServerFixture.CreateContext(connection);
        var act = () => Service(db).GetAcceptedAsync(limit);

        (await act.Should().ThrowAsync<ValidationFailedException>())
            .Which.Details.Should().ContainSingle(d => d.Field == "limit");
    }

    [Fact]
    public async Task Ingested_removes_the_user_link_and_is_idempotent()
    {
        var (connection, userId) = await ArrangeAsync();
        var id = await AddReportAsync(connection, userId);

        await SendAsync(connection, id, ReportOutcome.Ingested);
        await SendAsync(connection, id, ReportOutcome.Ingested);
        var otherVersion = () => SendAsync(connection, id, ReportOutcome.Ingested, "ds-other");
        var discard = () => SendAsync(connection, id, ReportOutcome.Discarded, null);

        await otherVersion.Should().ThrowAsync<ConflictException>();
        await discard.Should().ThrowAsync<ConflictException>();

        await using var db = SqlServerFixture.CreateContext(connection);
        var report = await db.Reports.SingleAsync();
        report.UserId.Should().BeNull();
        report.ScanId.Should().BeNull();
        report.ReviewNote.Should().BeNull();
        report.IngestionState.Should().Be(IngestionState.Ingested);
        report.DatasetVersion.Should().Be(Version);
    }

    [Theory]
    [InlineData(ReportStatus.PendingReview, ReportOutcome.Ingested)]
    [InlineData(ReportStatus.PendingReview, ReportOutcome.Discarded)]
    [InlineData(ReportStatus.Rejected, ReportOutcome.Ingested)]
    [InlineData(ReportStatus.Rejected, ReportOutcome.Discarded)]
    public async Task A_report_that_is_not_waiting_for_ingestion_is_a_conflict(
        ReportStatus status,
        ReportOutcome outcome)
    {
        var (connection, userId) = await ArrangeAsync();
        var id = await AddReportAsync(connection, userId, status);

        var act = () => SendAsync(connection, id, outcome);

        await act.Should().ThrowAsync<ConflictException>();
        await using var db = SqlServerFixture.CreateContext(connection);
        (await db.Reports.SingleAsync()).Status.Should().Be(status);
    }

    [Fact]
    public async Task Discarded_deletes_the_report_and_is_idempotent()
    {
        var (connection, userId) = await ArrangeAsync();
        var id = await AddReportAsync(connection, userId);

        await SendAsync(connection, id, ReportOutcome.Discarded, null);
        await SendAsync(connection, id, ReportOutcome.Discarded, null);

        await using var db = SqlServerFixture.CreateContext(connection);
        (await db.Reports.AnyAsync()).Should().BeFalse();
        (await db.ReviewDecisions.AnyAsync()).Should().BeFalse();
    }

    [Fact]
    public async Task Ingested_for_a_missing_report_is_not_found()
    {
        var (connection, _) = await ArrangeAsync();

        var act = () => SendAsync(connection, Guid.NewGuid(), ReportOutcome.Ingested);

        await act.Should().ThrowAsync<NotFoundException>();
    }
}
