using Rasid.Domain.Enums;

namespace Rasid.Application.DTOs.Admin;

public sealed record UserAdminSummaryDto(Guid Id, string Email, UserRole Role, UserStatus Status, DateTime CreatedAt);
