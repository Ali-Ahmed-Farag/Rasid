namespace Rasid.Application.DTOs.Auth;

/// <summary>شكل user في ردود v1: { id, email, role, createdAt }. displayName بيتخزن ومبيرجعش.</summary>
public sealed record UserDto(Guid Id, string Email, string Role, DateTime CreatedAt);
