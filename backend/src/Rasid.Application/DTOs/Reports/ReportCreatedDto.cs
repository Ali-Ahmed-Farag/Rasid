using Rasid.Domain.Enums;

namespace Rasid.Application.DTOs.Reports;

public sealed record ReportCreatedDto(Guid Id, ReportStatus Status, DateTime CreatedAt);
