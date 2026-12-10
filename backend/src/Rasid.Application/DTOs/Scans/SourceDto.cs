using Rasid.Domain.Enums;

namespace Rasid.Application.DTOs.Scans;

public sealed record SourceDto(SourceType Type, string Title, string? Url);