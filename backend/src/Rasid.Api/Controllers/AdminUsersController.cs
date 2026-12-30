using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Rasid.Application.Common;
using Rasid.Application.DTOs.Admin;
using Rasid.Application.Interfaces;
using Rasid.Application.Security;
using Rasid.Domain.Enums;

namespace Rasid.Api.Controllers;

[ApiController]
[Route("api/admin/users")]
[Produces("application/json")]
[Authorize(Policy = Permissions.AdminArea)]
public sealed class AdminUsersController : ControllerBase
{
    private readonly IUserAdminService _users;

    public AdminUsersController(IUserAdminService users)
    {
        _users = users;
    }

    /// <summary>Lists users, newest first, optionally by role.</summary>
    [HttpGet]
    [ProducesResponseType(typeof(PagedResult<UserAdminSummaryDto>), StatusCodes.Status200OK)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status400BadRequest)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status401Unauthorized)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status403Forbidden)]
    public async Task<IActionResult> List(
        [FromQuery] UserRole? role = null,
        [FromQuery] int page = 1,
        [FromQuery] int pageSize = PageQuery.DefaultPageSize,
        CancellationToken cancellationToken = default)
    {
        return Ok(await _users.ListAsync(role, new PageQuery(page, pageSize), cancellationToken));
    }

    /// <summary>Changes a user's role. Not allowed on yourself or on the last admin.</summary>
    [HttpPut("{id:guid}/role")]
    [ProducesResponseType(typeof(RoleChangedDto), StatusCodes.Status200OK)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status400BadRequest)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status401Unauthorized)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status403Forbidden)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status404NotFound)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status409Conflict)]
    public async Task<IActionResult> ChangeRole(
        Guid id,
        [FromBody] ChangeRoleRequest request,
        CancellationToken cancellationToken)
    {
        return Ok(await _users.ChangeRoleAsync(id, request, cancellationToken));
    }
}
