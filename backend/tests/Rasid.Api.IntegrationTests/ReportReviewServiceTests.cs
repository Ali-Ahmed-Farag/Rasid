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
using Rasid.Infrastructure.Persistence;

namespace Rasid.Api.IntegrationTests;

public sealed class ReportReviewServiceTests : IClassFixture<SqlServerFixture>
{
    private const string Phone = "01012345678";

    private static readonly DateTime Now = new(2026, 12, 24, 10, 0, 0, DateTimeKind.Utc);

    private readonly SqlServerFixture _fixture;

    public ReportReviewServiceTests(SqlServerFixture fixture)
    {
        _fixture = fixture;
    }

    /// <summary>Hides the phone and grows "@" into a placeholder. The hook runs once, mid request.</summary>
    private sealed class StubScrubber(Action? onFirstCall = null) : IScrubber
    {
        private Action? _hook = onFirstCall;

        public ScrubResult Scrub(string text)
        {
            var hook = _hook;
            _hook = null;
            hook?.Invoke();

            var clean = text
                .Replace(Phone, "[PHONE]", StringComparison.Ordinal)
                .Replace("@", "[EMAIL]", StringComparison.Ordinal);

            return new ScrubResult(clean, "test");
        }
    }

    private sealed class FailingScrubber : IScrubber
    {
        public ScrubResult Scrub(string text) => throw new ScrubFailedException();
    }

    private static ReportReviewService Service(AppDbContext db, Guid reviewerId, IScrubber? scrubber = null) => new(
        db,
        new TestCurrentUser { UserId = reviewerId, Role = UserRole.Reviewer },
        new FakeClock(Now),
        scrubber ?? new StubScrubber(),
        new AuditLogger(db, new FakeClock(Now)),
        new ReviewReportRequestValidator(),
        new PageQueryValidator());

    private async Task<(string Connection, Guid UserId, Guid ReviewerId)> ArrangeAsync()
    {
        var connection = await _fixture.CreateMigratedDatabaseAsync();
        var user = User.Create($"{Guid.NewGuid():N}@example.com", "Ali", "hash", Now);
        var reviewer = User.CreateWithRole(
            $"{Guid.NewGuid():N}@example.com",
            "Mona",
            "hash",
            UserRole.Reviewer,
            Now);

        await using var db = SqlServerFixture.CreateContext(connection);
        db.Users.AddRange(user, reviewer);
        await db.SaveChangesAsync();

        return (connection, user.Id, reviewer.Id);
    }

    private static async Task<Guid> AddReportAsync(
        string connection,
        Guid userId,
        Category? category = Category.Scam,
        DateTime? createdAt = null)
    {
        var report = Report.Create(userId, null, "some report text", category, null, true, createdAt ?? Now);

        await using var db = SqlServerFixture.CreateContext(connection);
        db.Reports.Add(report);
        await db.SaveChangesAsync();

        return report.Id;
    }

    private static ReviewReportRequest Accept(Category? category = null, string? note = null) =>
        new(ReviewAction.Accept, category, note);

    private static ReviewReportRequest Reject() => new(ReviewAction.Reject, Category.Scam, "ignored note");

    private static async Task AssertUntouchedAsync(string connection)
    {
        await using var db = SqlServerFixture.CreateContext(connection);
        (await db.Reports.SingleAsync()).Status.Should().Be(ReportStatus.PendingReview);
        (await db.ReviewDecisions.AnyAsync()).Should().BeFalse();
        (await db.AuditLogs.AnyAsync()).Should().BeFalse();
    }

    [Fact]
    public async Task Accept_saves_the_report_the_decision_and_the_audit_row()
    {
        var (connection, userId, reviewerId) = await ArrangeAsync();
        var id = await AddReportAsync(connection, userId);

        await using (var db = SqlServerFixture.CreateContext(connection))
        {
            var result = await Service(db, reviewerId).ReviewAsync(id, Accept(note: $"  called {Phone}  "));

            result.Status.Should().Be(ReportStatus.Accepted);
            result.Category.Should().Be(Category.Scam);
            result.Note.Should().Be("called [PHONE]");
            result.Decision.Should().Be(ReviewAction.Accept);
        }

        await using var check = SqlServerFixture.CreateContext(connection);
        var report = await check.Reports.SingleAsync();
        report.IngestionState.Should().Be(IngestionState.Pending);
        report.ReviewedBy.Should().Be(reviewerId);
        (await check.ReviewDecisions.SingleAsync()).Decision.Should().Be(ReviewAction.Accept);

        var audit = await check.AuditLogs.SingleAsync();
        audit.Action.Should().Be(AuditActions.ReportReview);
        audit.TargetId.Should().Be(id.ToString());
    }

    [Fact]
    public async Task The_reviewer_category_wins()
    {
        var (connection, userId, reviewerId) = await ArrangeAsync();
        var id = await AddReportAsync(connection, userId);

        await using var db = SqlServerFixture.CreateContext(connection);
        var result = await Service(db, reviewerId).ReviewAsync(id, Accept(Category.Misinformation));

        result.Category.Should().Be(Category.Misinformation);
    }

    [Fact]
    public async Task Accept_without_any_category_is_a_validation_error_on_category()
    {
        var (connection, userId, reviewerId) = await ArrangeAsync();
        var id = await AddReportAsync(connection, userId, category: null);

        await using var db = SqlServerFixture.CreateContext(connection);
        var act = () => Service(db, reviewerId).ReviewAsync(id, Accept());

        (await act.Should().ThrowAsync<ValidationFailedException>())
            .Which.Details.Should().ContainSingle(d => d.Field == "category");
        await AssertUntouchedAsync(connection);
    }

    [Fact]
    public async Task Reject_clears_the_text_category_and_note()
    {
        var (connection, userId, reviewerId) = await ArrangeAsync();
        var id = await AddReportAsync(connection, userId);

        await using var db = SqlServerFixture.CreateContext(connection);
        var result = await Service(db, reviewerId).ReviewAsync(id, Reject());

        result.Status.Should().Be(ReportStatus.Rejected);
        result.CleanedText.Should().BeNull();
        result.Category.Should().BeNull();
        result.AnalysisSnapshot.Should().BeNull();
        result.Note.Should().BeNull();
    }

    [Fact]
    public async Task A_reviewed_report_cannot_be_reviewed_again()
    {
        var (connection, userId, reviewerId) = await ArrangeAsync();
        var id = await AddReportAsync(connection, userId);

        await using (var db = SqlServerFixture.CreateContext(connection))
        {
            await Service(db, reviewerId).ReviewAsync(id, Accept());
        }

        await using var second = SqlServerFixture.CreateContext(connection);
        var act = () => Service(second, reviewerId).ReviewAsync(id, Reject());

        await act.Should().ThrowAsync<ConflictException>();
        (await second.ReviewDecisions.CountAsync()).Should().Be(1);
    }

    [Fact]
    public async Task Two_concurrent_reviews_only_one_wins()
    {
        var (connection, userId, reviewerId) = await ArrangeAsync();
        var id = await AddReportAsync(connection, userId);

        // The other reviewer rejects after this request has already read the report.
        var scrubber = new StubScrubber(() =>
        {
            using var other = SqlServerFixture.CreateContext(connection);
            var report = other.Reports.Single(x => x.Id == id);
            other.ReviewDecisions.Add(report.Reject(reviewerId, Now));
            other.SaveChanges();
        });

        await using var db = SqlServerFixture.CreateContext(connection);
        var act = () => Service(db, reviewerId, scrubber).ReviewAsync(id, Accept(note: "note"));

        await act.Should().ThrowAsync<ConflictException>();

        await using var check = SqlServerFixture.CreateContext(connection);
        (await check.Reports.SingleAsync()).Status.Should().Be(ReportStatus.Rejected);
        (await check.ReviewDecisions.CountAsync()).Should().Be(1);
        (await check.AuditLogs.AnyAsync()).Should().BeFalse();
    }

    [Fact]
    public async Task A_note_scrub_failure_saves_nothing()
    {
        var (connection, userId, reviewerId) = await ArrangeAsync();
        var id = await AddReportAsync(connection, userId);

        await using var db = SqlServerFixture.CreateContext(connection);
        var act = () => Service(db, reviewerId, new FailingScrubber()).ReviewAsync(id, Accept(note: "note"));

        await act.Should().ThrowAsync<ScrubFailedException>();
        await AssertUntouchedAsync(connection);
    }

    [Fact]
    public async Task A_note_that_grows_is_cut_without_splitting_a_placeholder()
    {
        var (connection, userId, reviewerId) = await ArrangeAsync();
        var id = await AddReportAsync(connection, userId);
        var prefix = new string('a', Report.MaxReviewNoteLength - 3);

        await using var db = SqlServerFixture.CreateContext(connection);
        var result = await Service(db, reviewerId).ReviewAsync(id, Accept(note: prefix + "@"));

        result.Note.Should().Be(prefix);
    }

    [Fact]
    public async Task A_blank_note_is_stored_as_null()
    {
        var (connection, userId, reviewerId) = await ArrangeAsync();
        var id = await AddReportAsync(connection, userId);

        await using var db = SqlServerFixture.CreateContext(connection);
        var result = await Service(db, reviewerId).ReviewAsync(id, Accept(note: "   "));

        result.Note.Should().BeNull();
    }

    [Fact]
    public async Task An_unknown_report_is_not_found()
    {
        var (connection, _, reviewerId) = await ArrangeAsync();

        await using var db = SqlServerFixture.CreateContext(connection);
        var get = () => Service(db, reviewerId).GetAsync(Guid.NewGuid());
        var review = () => Service(db, reviewerId).ReviewAsync(Guid.NewGuid(), Reject());

        await get.Should().ThrowAsync<NotFoundException>();
        await review.Should().ThrowAsync<NotFoundException>();
    }

    [Fact]
    public async Task List_returns_pending_reports_oldest_first_by_default()
    {
        var (connection, userId, reviewerId) = await ArrangeAsync();
        var newer = await AddReportAsync(connection, userId, createdAt: Now);
        var older = await AddReportAsync(connection, userId, createdAt: Now.AddHours(-1));

        await using var db = SqlServerFixture.CreateContext(connection);
        var service = Service(db, reviewerId);

        var pending = await service.ListAsync(null, new PageQuery(1, 20));
        pending.Items.Select(x => x.Id).Should().Equal(older, newer);

        await service.ReviewAsync(older, Reject());

        (await service.ListAsync(null, new PageQuery(1, 20))).Items.Select(x => x.Id).Should().Equal(newer);
        (await service.ListAsync(ReportStatus.Rejected, new PageQuery(1, 20)))
            .Items.Select(x => x.Id).Should().Equal(older);
    }

    [Fact]
    public async Task List_rejects_an_undefined_status()
    {
        var (connection, _, reviewerId) = await ArrangeAsync();

        await using var db = SqlServerFixture.CreateContext(connection);
        var act = () => Service(db, reviewerId).ListAsync((ReportStatus)99, new PageQuery(1, 20));

        (await act.Should().ThrowAsync<ValidationFailedException>())
            .Which.Details.Should().ContainSingle(d => d.Field == "status");
    }
}
