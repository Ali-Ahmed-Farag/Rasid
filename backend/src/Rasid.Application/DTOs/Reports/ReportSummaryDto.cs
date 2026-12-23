using Rasid.Domain.Enums;

namespace Rasid.Application.DTOs.Reports;

public sealed record ReportSummaryDto(
    Guid Id,
    ReportStatus Status,
    DateTime CreatedAt,
    DateTime? ReviewedAt);
