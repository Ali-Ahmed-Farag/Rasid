namespace Rasid.Application.DTOs.Reports;

/// <summary>Exactly one of ScanId or Text. A blank Text counts as absent.</summary>
public sealed record CreateReportRequest(Guid? ScanId, string? Text, bool ConsentGiven);
