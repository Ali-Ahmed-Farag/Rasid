using Rasid.Domain.Enums;

namespace Rasid.Application.DTOs.Scans;

public sealed record ScanSummaryDto(
    Guid Id,
    ScanStatus Status,
    InputType InputType,
    Verdict? Verdict,
    Category? Category,
    DateTime CreatedAt);