using Rasid.Domain.Enums;

namespace Rasid.Application.DTOs.Internal;

public sealed record AcceptedReportDto(Guid ReportId, string CleanedText, Category Category);

/// <param name="PendingCount">Sent in the X-Pending-Count header.</param>
public sealed record AcceptedReportsResult(IReadOnlyList<AcceptedReportDto> Items, int PendingCount);
