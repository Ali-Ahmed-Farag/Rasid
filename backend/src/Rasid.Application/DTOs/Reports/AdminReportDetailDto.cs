using Rasid.Domain.Enums;

namespace Rasid.Application.DTOs.Reports;

/// <summary>Reviewer view. It never carries a scan id or a user id.</summary>
public sealed record AdminReportDetailDto(
    Guid Id,
    ReportStatus Status,
    string? CleanedText,
    AnalysisSnapshotDto? AnalysisSnapshot,
    Category? Category,
    bool ConsentGiven,
    ReviewAction? Decision,
    string? Note,
    DateTime SubmittedAt,
    DateTime? ReviewedAt);
