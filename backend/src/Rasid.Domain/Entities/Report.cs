using Rasid.Domain.Common;
using Rasid.Domain.Enums;

namespace Rasid.Domain.Entities;

/// <summary>A user report. Id is the stable reportId shared with the data pipelines.</summary>
public class Report : BaseEntity
{
    public const int MaxReviewNoteLength = 500;
    public const int MaxDatasetVersionLength = 64;

    private Report()
    {
        // For EF Core.
    }

    /// <summary>Cleared once the report is ingested.</summary>
    public Guid? UserId { get; private set; }

    /// <summary>Internal reference only. Null for direct text, deleted scans and ingested reports.</summary>
    public Guid? ScanId { get; private set; }

    public ReportStatus Status { get; private set; }

    /// <summary>Scrubbed text. Null after rejection.</summary>
    public string? CleanedText { get; private set; }

    public Category? Category { get; private set; }

    public string? AnalysisSnapshotJson { get; private set; }

    public bool ConsentGiven { get; private set; }

    public IngestionState IngestionState { get; private set; }

    public string? DatasetVersion { get; private set; }

    public string? ReviewNote { get; private set; }

    public DateTime CreatedAt { get; private set; }

    public DateTime? ReviewedAt { get; private set; }

    public Guid? ReviewedBy { get; private set; }

    public byte[] RowVersion { get; private set; } = [];

    /// <summary>The caller must pass text that already went through the scrubber.</summary>
    public static Report Create(
        Guid userId,
        Guid? scanId,
        string cleanedText,
        Category? category,
        string? analysisSnapshotJson,
        bool consentGiven,
        DateTime now)
    {
        if (string.IsNullOrWhiteSpace(cleanedText))
        {
            throw new ArgumentException("A report needs text.", nameof(cleanedText));
        }

        if (!consentGiven)
        {
            throw new ArgumentException("A report needs consent.", nameof(consentGiven));
        }

        return new Report
        {
            UserId = userId,
            ScanId = scanId,
            Status = ReportStatus.PendingReview,
            CleanedText = cleanedText,
            Category = category,
            AnalysisSnapshotJson = analysisSnapshotJson,
            ConsentGiven = true,
            IngestionState = IngestionState.None,
            CreatedAt = now,
        };
    }

    /// <summary>The reviewer category wins, otherwise the snapshot one; one of them is required.</summary>
    public ReviewDecision Accept(Guid reviewerId, Category? reviewerCategory, string? scrubbedNote, DateTime now)
    {
        EnsurePendingReview(ReportStatus.Accepted);

        var category = reviewerCategory ?? Category
            ?? throw new ArgumentException("Accepting a report needs a category.", nameof(reviewerCategory));

        if (scrubbedNote?.Length > MaxReviewNoteLength)
        {
            throw new ArgumentException(
                $"Review note is at most {MaxReviewNoteLength} characters.",
                nameof(scrubbedNote));
        }

        Status = ReportStatus.Accepted;
        Category = category;
        ReviewNote = scrubbedNote;
        AnalysisSnapshotJson = null;
        IngestionState = IngestionState.Pending;
        ReviewedAt = now;
        ReviewedBy = reviewerId;

        return ReviewDecision.Create(Id, reviewerId, ReviewAction.Accept, now);
    }

    public ReviewDecision Reject(Guid reviewerId, DateTime now)
    {
        EnsurePendingReview(ReportStatus.Rejected);

        Status = ReportStatus.Rejected;
        CleanedText = null;
        Category = null;
        AnalysisSnapshotJson = null;
        ReviewNote = null;
        ReviewedAt = now;
        ReviewedBy = reviewerId;

        return ReviewDecision.Create(Id, reviewerId, ReviewAction.Reject, now);
    }

    /// <summary>Removes the link to the user and the scan. Repeated outcomes are handled by the service.</summary>
    public void MarkIngested(string datasetVersion)
    {
        if (string.IsNullOrWhiteSpace(datasetVersion) || datasetVersion.Length > MaxDatasetVersionLength)
        {
            throw new ArgumentException(
                $"Dataset version is required and at most {MaxDatasetVersionLength} characters.",
                nameof(datasetVersion));
        }

        if (Status != ReportStatus.Accepted || IngestionState != IngestionState.Pending)
        {
            throw new InvalidStateTransitionException(
                nameof(Report),
                $"{Status}/{IngestionState}",
                nameof(IngestionState.Ingested));
        }

        IngestionState = IngestionState.Ingested;
        DatasetVersion = datasetVersion;
        ReviewNote = null;
        UserId = null;
        ScanId = null;
    }

    private void EnsurePendingReview(ReportStatus target)
    {
        if (Status != ReportStatus.PendingReview)
        {
            throw new InvalidStateTransitionException(nameof(Report), Status.ToString(), target.ToString());
        }
    }
}
