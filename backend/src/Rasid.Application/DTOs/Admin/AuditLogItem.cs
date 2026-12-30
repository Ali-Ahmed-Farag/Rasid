namespace Rasid.Application.DTOs.Admin;

public sealed record AuditLogItem(
    Guid Id,
    Guid ActorId,
    string Action,
    string? TargetType,
    string? TargetId,
    DateTime CreatedAt);
