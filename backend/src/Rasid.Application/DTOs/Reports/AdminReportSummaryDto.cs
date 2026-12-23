using Rasid.Domain.Enums;

namespace Rasid.Application.DTOs.Reports;

public sealed record AdminReportSummaryDto(Guid Id, ReportStatus Status, DateTime SubmittedAt);
