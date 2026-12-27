namespace Rasid.Application.DTOs.Alerts;

/// <summary>Dates need "Z" or an offset. StartsAt defaults to now.</summary>
public sealed record CreateAlertRequest(string? Title, string? Description, DateTime? StartsAt, DateTime? EndsAt);
