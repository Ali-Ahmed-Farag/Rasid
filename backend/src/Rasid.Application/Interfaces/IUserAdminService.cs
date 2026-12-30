using Rasid.Application.Common;
using Rasid.Application.DTOs.Admin;
using Rasid.Domain.Enums;

namespace Rasid.Application.Interfaces;

public interface IUserAdminService
{
    /// <summary>Newest first. A null role means all roles.</summary>
    Task<PagedResult<UserAdminSummaryDto>> ListAsync(
        UserRole? role,
        PageQuery query,
        CancellationToken cancellationToken = default);

    /// <summary>An admin can't change their own role, and the last active admin stays (BD-89).</summary>
    Task<RoleChangedDto> ChangeRoleAsync(
        Guid id,
        ChangeRoleRequest request,
        CancellationToken cancellationToken = default);
}
