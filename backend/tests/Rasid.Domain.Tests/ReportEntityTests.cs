using Rasid.Domain.Common;
using Rasid.Domain.Entities;
using Rasid.Domain.Enums;

namespace Rasid.Domain.Tests;

public class ReportEntityTests
{
    private static readonly DateTime Now = new(2026, 12, 23, 10, 0, 0, DateTimeKind.Utc);
    private static readonly Guid Reviewer = Guid.NewGuid();

    private static Report NewReport(Category? category = Category.Scam) =>
        Report.Create(Guid.NewGuid(), Guid.NewGuid(), "cleaned", category, "{}", true, Now);

    [Fact]
    public void Create_starts_pending_review_and_not_ingested()
    {
        var report = NewReport();

        report.Status.Should().Be(ReportStatus.PendingReview);
        report.IngestionState.Should().Be(IngestionState.None);
        report.ConsentGiven.Should().BeTrue();
        report.CreatedAt.Should().Be(Now);
        report.ReviewedAt.Should().BeNull();
    }

    [Theory]
    [InlineData("", true)]
    [InlineData("   ", true)]
    [InlineData("text", false)]
    public void Create_without_text_or_consent_is_rejected(string text, bool consent)
    {
        Action act = () => Report.Create(Guid.NewGuid(), null, text, null, null, consent, Now);

        act.Should().Throw<ArgumentException>();
    }

    [Theory]
    [InlineData(null, Category.Scam)]
    [InlineData(Category.Normal, Category.Normal)]
    public void Accept_prefers_the_reviewer_category(Category? reviewerCategory, Category expected)
    {
        var report = NewReport(Category.Scam);

        var decision = report.Accept(Reviewer, reviewerCategory, "note", Now.AddMinutes(1));

        report.Status.Should().Be(ReportStatus.Accepted);
        report.Category.Should().Be(expected);
        report.IngestionState.Should().Be(IngestionState.Pending);
        report.AnalysisSnapshotJson.Should().BeNull();
        report.ReviewNote.Should().Be("note");
        report.ReviewedBy.Should().Be(Reviewer);
        report.ReviewedAt.Should().Be(Now.AddMinutes(1));
        decision.ReportId.Should().Be(report.Id);
        decision.Decision.Should().Be(ReviewAction.Accept);
    }

    [Fact]
    public void Accept_without_any_category_is_rejected_and_changes_nothing()
    {
        var report = NewReport(null);

        Action act = () => report.Accept(Reviewer, null, null, Now);

        act.Should().Throw<ArgumentException>();
        report.Status.Should().Be(ReportStatus.PendingReview);
        report.AnalysisSnapshotJson.Should().Be("{}");
    }

    [Fact]
    public void Accept_with_a_too_long_note_is_rejected()
    {
        var report = NewReport();

        Action act = () => report.Accept(Reviewer, null, new string('x', Report.MaxReviewNoteLength + 1), Now);

        act.Should().Throw<ArgumentException>();
        report.Status.Should().Be(ReportStatus.PendingReview);
    }

    [Fact]
    public void Reject_clears_all_the_content()
    {
        var report = NewReport();

        var decision = report.Reject(Reviewer, Now);

        report.Status.Should().Be(ReportStatus.Rejected);
        report.CleanedText.Should().BeNull();
        report.Category.Should().BeNull();
        report.AnalysisSnapshotJson.Should().BeNull();
        report.ReviewNote.Should().BeNull();
        report.IngestionState.Should().Be(IngestionState.None);
        decision.Decision.Should().Be(ReviewAction.Reject);
    }

    [Fact]
    public void A_report_is_reviewed_only_once()
    {
        var report = NewReport();
        report.Reject(Reviewer, Now);

        Action accept = () => report.Accept(Reviewer, Category.Scam, null, Now);
        Action reject = () => report.Reject(Reviewer, Now);

        accept.Should().Throw<InvalidStateTransitionException>();
        reject.Should().Throw<InvalidStateTransitionException>();
    }

    [Fact]
    public void MarkIngested_removes_the_identity_and_the_note()
    {
        var report = NewReport();
        report.Accept(Reviewer, null, "note", Now);

        report.MarkIngested("ds-1");

        report.IngestionState.Should().Be(IngestionState.Ingested);
        report.DatasetVersion.Should().Be("ds-1");
        report.UserId.Should().BeNull();
        report.ScanId.Should().BeNull();
        report.ReviewNote.Should().BeNull();

        Action again = () => report.MarkIngested("ds-1");
        again.Should().Throw<InvalidStateTransitionException>();
    }

    [Fact]
    public void MarkIngested_before_acceptance_is_rejected()
    {
        var report = NewReport();

        Action act = () => report.MarkIngested("ds-1");

        act.Should().Throw<InvalidStateTransitionException>();
    }

    [Theory]
    [InlineData(0)]
    [InlineData(Report.MaxDatasetVersionLength + 1)]
    public void MarkIngested_with_an_invalid_version_length_is_rejected(int length)
    {
        var report = NewReport();
        report.Accept(Reviewer, null, null, Now);

        Action act = () => report.MarkIngested(new string('v', length));

        act.Should().Throw<ArgumentException>();
    }
}
