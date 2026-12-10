using Rasid.Domain.Enums;

namespace Rasid.Application.DTOs.Scans;

public sealed record ScanAcceptedDto(
    Guid Id,
    ScanStatus Status,
    InputType InputType,
    DateTime CreatedAt);