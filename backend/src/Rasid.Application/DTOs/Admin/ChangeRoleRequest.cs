using Rasid.Domain.Enums;

namespace Rasid.Application.DTOs.Admin;

public sealed record ChangeRoleRequest(UserRole? Role);
