namespace Rasid.Application.DTOs.Alerts;

public sealed record AlertDetailDto(
    Guid Id,
    string Title,
    string Description,
    DateTime StartsAt,
    DateTime? EndsAt,
    DateTime CreatedAt);
