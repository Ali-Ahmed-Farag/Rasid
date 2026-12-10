using Rasid.Domain.Enums;

namespace Rasid.Application.DTOs.Scans;

public sealed record CreateScanRequest(InputType InputType, string Content);