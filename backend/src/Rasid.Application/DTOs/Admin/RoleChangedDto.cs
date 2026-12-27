using Rasid.Domain.Enums;

namespace Rasid.Application.DTOs.Admin;

public sealed record RoleChangedDto(Guid Id, UserRole Role, DateTime UpdatedAt);
